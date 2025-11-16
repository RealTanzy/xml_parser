#!/usr/bin/env python3
"""
Compare original vs improved line follower algorithms.
"""

from bs_parser import BeautifulSoupSVGParser
from line_follower import LineFollowerAnalyzer
from line_follower_v2 import ImprovedLineFollower

def main():
    svg_file = "MEDIUM.XML"
    
    print(f"\n{'='*80}")
    print(f"LINE FOLLOWER COMPARISON - {svg_file}")
    print(f"{'='*80}\n")
    
    with open(svg_file, 'r') as f:
        svg_content = f.read()
    
    # Parse SVG
    print("🔍 Parsing SVG...")
    parser = BeautifulSoupSVGParser()
    nodes, connections = parser.parse_svg(svg_content)
    
    print(f"\n📊 DETECTED ELEMENTS:")
    print(f"   Total nodes: {len(nodes)}")
    input_nodes = [n for n in nodes.values() if n['type'] == 'input']
    output_nodes = [n for n in nodes.values() if n['type'] == 'output']
    intermediate_nodes = [n for n in nodes.values() if n['type'] == 'intermediate']
    print(f"   Inputs: {len(input_nodes)}, Outputs: {len(output_nodes)}, Intermediates: {len(intermediate_nodes)}")
    print(f"   Raw connections: {len(connections)}")
    
    # Test V1 (Original)
    print(f"\n{'='*80}")
    print("ALGORITHM V1 - ORIGINAL (Full Path Tracking)")
    print(f"{'='*80}")
    analyzer_v1 = LineFollowerAnalyzer(nodes, connections)
    mappings_v1 = analyzer_v1.trace_all_paths()
    summary_v1 = analyzer_v1.get_connectivity_summary()
    
    # Test V2 (Improved)
    print(f"\n{'='*80}")
    print("ALGORITHM V2 - IMPROVED (Transparent Intermediates)")
    print(f"{'='*80}")
    analyzer_v2 = ImprovedLineFollower(nodes, connections)
    mappings_v2 = analyzer_v2.trace_all_paths()
    summary_v2 = analyzer_v2.get_connectivity_summary()
    
    # Comparison
    print(f"\n{'='*80}")
    print("COMPARISON SUMMARY")
    print(f"{'='*80}")
    
    print(f"\n📊 CONNECTIVITY METRICS:")
    print(f"{'Metric':<40} {'V1 (Original)':<20} {'V2 (Improved)'}")
    print(f"{'-'*80}")
    print(f"{'Total Paths Found':<40} {len(mappings_v1):<20} {len(mappings_v2)}")
    print(f"{'Connected Inputs':<40} {summary_v1['inputs_with_outputs']}/{summary_v1['total_inputs']:<20} {summary_v2['inputs_with_outputs']}/{summary_v2['total_inputs']}")
    print(f"{'Connectivity Rate':<40} {summary_v1.get('connectivity_rate', 0)}%{'':<18} {summary_v2.get('connectivity_rate', 0)}%")
    print(f"{'Reachable Outputs':<40} {summary_v1['outputs_with_inputs']}/{summary_v1['total_outputs']:<20} {summary_v2['outputs_with_inputs']}/{summary_v2['total_outputs']}")
    print(f"{'Avg Path Length':<40} {summary_v1['avg_path_length']:.1f}{'':<18} {summary_v2['avg_path_length']:.1f}")
    
    # Find unique mappings in each
    set_v1 = set(mappings_v1)
    set_v2 = set(mappings_v2)
    
    only_in_v1 = set_v1 - set_v2
    only_in_v2 = set_v2 - set_v1
    common = set_v1 & set_v2
    
    print(f"\n📊 MAPPING DIFFERENCES:")
    print(f"   Common mappings: {len(common)}")
    print(f"   Only in V1: {len(only_in_v1)}")
    print(f"   Only in V2: {len(only_in_v2)}")
    
    if only_in_v1:
        print(f"\n   Mappings only in V1 (may include indirect paths):")
        for out, inp in list(only_in_v1)[:5]:
            print(f"      {inp} → {out}")
        if len(only_in_v1) > 5:
            print(f"      ... and {len(only_in_v1) - 5} more")
    
    if only_in_v2:
        print(f"\n   Mappings only in V2 (new direct connections found):")
        for out, inp in list(only_in_v2)[:5]:
            print(f"      {inp} → {out}")
        if len(only_in_v2) > 5:
            print(f"      ... and {len(only_in_v2) - 5} more")
    
    print(f"\n{'='*80}")
    print("RECOMMENDATION")
    print(f"{'='*80}")
    
    if len(mappings_v2) >= len(mappings_v1):
        print("✅ V2 (Improved) finds equal or more connections")
        print("   V2 treats intermediates as transparent, creating cleaner direct paths")
        print("   ➡️  RECOMMENDED: Use V2 for production")
    else:
        print("⚠️  V1 (Original) finds more connections")
        print("   V2 may be missing some paths - review intermediate node handling")
        print("   ➡️  Use V1 if you need all possible paths including indirect ones")
    
    print(f"\n{'='*80}\n")

if __name__ == "__main__":
    main()
