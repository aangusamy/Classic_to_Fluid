"""CLI Entry Point for PeopleSoft Classic-to-Fluid Migration Agent.

Usage:
  python -m src.cli analyze <xml_file> [--output-dir ./output]
  python -m src.cli transform <xml_file> [--output-dir ./output]
  python -m src.cli report <xml_file> [--output-dir ./output]
  python -m src.cli all <xml_file> [--output-dir ./output]

Commands:
  analyze   - Parse XML and display analysis summary
  transform - Parse, analyze, and generate Fluid XML
  report    - Generate all reports (summary, risk, migration plan, checklist)
  all       - Full pipeline: parse, analyze, transform, generate, report
"""
import argparse
import sys
import os
import json

from src.parsers.xml_parser import PSProjectXMLParser
from src.parsers.graph_builder import MetadataGraphBuilder
from src.analyzers.layout_analyzer import LayoutAnalyzer
from src.analyzers.peoplecode_analyzer import PeopleCodeAnalyzer
from src.analyzers.risk_engine import RiskEngine
from src.transformers.fluid_transformer import FluidTransformer
from src.generators.xml_generator import PSXMLGenerator
from src.generators.report_generator import ReportGenerator


def main():
    parser = argparse.ArgumentParser(
        description='PeopleSoft Classic-to-Fluid Migration Agent',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.cli all TEST_FLUID/TEST_FLUID.XML --output-dir ./output
  python -m src.cli analyze TEST_FLUID/TEST_FLUID.XML
  python -m src.cli transform TEST_FLUID/TEST_FLUID.XML -o ./fluid_output
        """
    )
    parser.add_argument('command', choices=['analyze', 'transform', 'report', 'all'],
                        help='Command to execute')
    parser.add_argument('xml_file', help='Path to PeopleSoft project XML export')
    parser.add_argument('--output-dir', '-o', default='./output',
                        help='Output directory for generated files (default: ./output)')
    parser.add_argument('--component', '-c', default=None,
                        help='Specific component to process (default: all)')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose output')
    args = parser.parse_args()

    if not os.path.exists(args.xml_file):
        print(f"ERROR: XML file not found: {args.xml_file}")
        sys.exit(1)

    run_pipeline(args)


def run_pipeline(args):
    """Execute the migration pipeline."""

    # ========== Layer 1: XML Parser ==========
    print(f"[1/7] Parsing XML: {args.xml_file}")
    xml_parser = PSProjectXMLParser(args.xml_file)
    xml_parser.parse()

    summary = xml_parser.get_summary()
    print(f"      Project: {summary['project']} (DB: {summary['source_db']})")
    print(f"      Records: {summary['records']}, Pages: {summary['pages']}, "
          f"Components: {summary['components']}, PeopleCode: {summary['peoplecode']}")

    if summary['components'] == 0:
        print("WARNING: No components found in the XML file.")
        if args.command in ('transform', 'all'):
            print("Cannot perform transformation without components.")
            sys.exit(1)

    # ========== Layer 2: Graph Builder ==========
    print(f"[2/7] Building metadata graph...")
    builder = MetadataGraphBuilder(xml_parser)
    builder.build()

    component_names = list(builder.component_graph.keys())
    if args.component:
        if args.component not in builder.component_graph:
            print(f"ERROR: Component '{args.component}' not found. Available: {component_names}")
            sys.exit(1)
        component_names = [args.component]

    print(f"      Components: {', '.join(component_names)}")

    # ========== Layer 3: Layout Analyzer ==========
    print(f"[3/7] Analyzing page layouts...")
    layout_analyzer = LayoutAnalyzer()
    layouts = {}

    for comp_name in component_names:
        comp_node = builder.component_graph[comp_name]
        for page_node in comp_node.page_nodes:
            tree = layout_analyzer.analyze_page(page_node)
            layouts[page_node.page_def.pnl_name] = tree
            if args.verbose:
                ls = layout_analyzer.get_layout_summary(tree)
                print(f"      {tree.page_name}: {ls['total_data_fields']} fields, "
                      f"{ls['group_boxes']} groups, {ls['grids']} grids")

    print(f"      Analyzed {len(layouts)} pages")

    # ========== Layer 4: PeopleCode Analyzer ==========
    print(f"[4/7] Analyzing PeopleCode...")
    pc_analyzer = PeopleCodeAnalyzer()
    pc_analyses = pc_analyzer.analyze_all(xml_parser.peoplecode)
    agg = pc_analyzer.get_aggregate_risk(pc_analyses)

    print(f"      {agg['total_programs']} programs, "
          f"{agg['total_findings']} findings, "
          f"{agg['high_risk_count']} high-risk")

    # ========== Layer 7: Risk Assessment ==========
    print(f"[5/7] Assessing risk and complexity...")
    risk_engine = RiskEngine()
    assessments = {}

    for comp_name in component_names:
        comp_node = builder.component_graph[comp_name]
        assessment = risk_engine.assess(comp_node, pc_analyses, xml_parser.records)
        assessments[comp_name] = assessment
        print(f"      {comp_name}: Level {assessment.risk_level} "
              f"({assessment.risk_label}) - Score: {assessment.total_score:.1f}")

    # Early exit for analyze-only
    if args.command == 'analyze':
        print("\n===== ANALYSIS COMPLETE =====\n")
        for comp_name in component_names:
            comp_summary = builder.get_component_summary(comp_name)
            print(json.dumps(comp_summary, indent=2))
        return

    # ========== Layer 5: Fluid Transformation ==========
    fluid_components = {}
    fluid_pages = {}

    if args.command in ('transform', 'all'):
        print(f"[6/7] Transforming to Fluid...")
        transformer = FluidTransformer()

        for comp_name in component_names:
            comp_node = builder.component_graph[comp_name]

            # Transform component
            fluid_comp = transformer.transform_component(comp_node.component_def)
            fluid_components[fluid_comp.pnl_grp_name] = fluid_comp

            # Transform pages
            for page_node in comp_node.page_nodes:
                layout = layouts.get(page_node.page_def.pnl_name)
                if layout:
                    fluid_page = transformer.transform_page(page_node.page_def, layout)
                    fluid_pages[fluid_page.pnl_name] = fluid_page
                    if args.verbose:
                        ts = transformer.get_transformation_summary(
                            page_node.page_def, fluid_page)
                        print(f"      {ts['original_name']} -> {ts['fluid_name']} "
                              f"({ts['original_field_count']} -> {ts['fluid_field_count']} fields)")

            # Also transform subpages that aren't direct component pages
            for page_node in comp_node.page_nodes:
                for sub_node in page_node.sub_pages:
                    sub_layout = layouts.get(sub_node.page_def.pnl_name)
                    if sub_layout:
                        fluid_sub = transformer.transform_page(sub_node.page_def, sub_layout)
                        if fluid_sub.pnl_name not in fluid_pages:
                            fluid_pages[fluid_sub.pnl_name] = fluid_sub

        print(f"      Generated {len(fluid_components)} component(s), "
              f"{len(fluid_pages)} page(s)")

        # ========== Layer 6: XML Generation ==========
        print(f"[7/7] Generating output files...")
        os.makedirs(args.output_dir, exist_ok=True)

        xml_gen = PSXMLGenerator()
        xml_path = xml_gen.generate(
            project=xml_parser.project,
            records=xml_parser.records,
            pages=fluid_pages,
            components=fluid_components,
            peoplecode=xml_parser.peoplecode,
            output_dir=args.output_dir,
        )
        print(f"      Fluid XML: {xml_path}")
    else:
        print(f"[6/7] Skipping transformation (report-only mode)")
        print(f"[7/7] Generating reports...")

    # ========== Report Generation ==========
    report_gen = ReportGenerator(args.output_dir)

    for comp_name in component_names:
        comp_node = builder.component_graph[comp_name]
        assessment = assessments[comp_name]

        # Component Summary
        path = report_gen.generate_component_summary(
            comp_node, assessment, layouts, pc_analyses)
        print(f"      Component Summary: {path}")

        # Risk Report
        path = report_gen.generate_risk_report(assessment, pc_analyses)
        print(f"      Risk Report: {path}")

        # Migration Plan
        path = report_gen.generate_migration_plan(
            comp_node, assessment, layouts, pc_analyses)
        print(f"      Migration Plan: {path}")

        # Testing Checklist
        path = report_gen.generate_testing_checklist(
            comp_node, assessment, pc_analyses)
        print(f"      Testing Checklist: {path}")

    print(f"\n===== MIGRATION COMPLETE =====")
    print(f"Output directory: {os.path.abspath(args.output_dir)}")

    # Print final summary
    for comp_name in component_names:
        assessment = assessments[comp_name]
        print(f"\nComponent: {comp_name}")
        print(f"  Risk Level: {assessment.risk_level} ({assessment.risk_label})")
        print(f"  Risk Score: {assessment.total_score:.1f}")
        print(f"  Recommendations:")
        for rec in assessment.recommendations[:3]:
            print(f"    - {rec}")


if __name__ == '__main__':
    main()
