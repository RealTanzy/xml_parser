#!/usr/bin/env python3
"""
Test script to show detailed path tracing with all intermediate nodes.
This demonstrates how signals flow from inputs through blocks to outputs.
"""

from bs_parser import BeautifulSoupSVGParser
from line_follower import LineFollowerAnalyzer

def main():
    # Read the SVG file
    svg_file = "MEDIUM.XML"
    
    print(f"\n{'='*80}")
    print(f"DETAILED PATH TRACING TEST - {svg_file}")
    print(f"{'='*80}\n")
    
    with open(svg_file, 'r') as f:
        svg_content = f.read()
    
    # Parse SVG
    print("🔍 Parsing SVG...")
    parser = BeautifulSoupSVGParser()
    nodes, connections = parser.parse_svg(svg_content)
    
    print(f"\n📊 DETECTED ELEMENTS:")
    print(f"   • Total nodes: {len(nodes)}")
    
    input_nodes = [n for n in nodes.values() if n['type'] == 'input']
    output_nodes = [n for n in nodes.values() if n['type'] == 'output']
    intermediate_nodes = [n for n in nodes.values() if n['type'] == 'intermediate']
    
    print(f"   • Input signals: {len(input_nodes)}")
    print(f"   • Output signals: {len(output_nodes)}")
    print(f"   • Intermediate blocks: {len(intermediate_nodes)}")
    print(f"   • Direct connections: {len(connections)}")
    
    # Show detected input signals (including mixed case)
    print(f"\n📥 DETECTED INPUT SIGNALS:")
    for node in input_nodes:
        label = node['label']
        if label.startswith('CmmSig') or label.startswith('CmmMod') or label.startswith('CmmUsrIf'):
            print(f"   ✓ {label} (mixed case pattern)")
        elif label.startswith('Unnamed'):
            print(f"   ? {label} (no signal name found)")
        else:
            print(f"   ✓ {label}")
    
    # Show detected output signals
    print(f"\n📤 DETECTED OUTPUT SIGNALS:")
    for node in output_nodes:
        print(f"   ✓ {node['label']}")
    
    # Create line follower analyzer
    print(f"\n🔗 INITIALIZING LINE FOLLOWER...")
    analyzer = LineFollowerAnalyzer(nodes, connections)
    
    # Trace all paths
    print(f"\n{'='*80}")
    print("TRACING PATHS FROM INPUTS TO OUTPUTS")
    print(f"{'='*80}")
    mappings = analyzer.trace_all_paths()
    
    # Get detailed paths with intermediates
    print(f"\n{'='*80}")
    print("DETAILED PATH VISUALIZATION (showing complete flow)")
    print(f"{'='*80}")
    detailed_paths = analyzer.trace_detailed_paths_with_intermediates()
    
    # Show summary
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"   Total Paths Found: {len(mappings)}")
    print(f"   Connected Inputs: {len(set(m[1] for m in mappings))}/{len(input_nodes)}")
    print(f"   Reachable Outputs: {len(set(m[0] for m in mappings))}/{len(output_nodes)}")
    
    # Show which inputs are isolated
    connected_inputs = set(m[1] for m in mappings)
    isolated_inputs = [n['label'] for n in input_nodes if n['label'] not in connected_inputs]
    
    if isolated_inputs:
        print(f"\n⚠️  ISOLATED INPUTS (no path to any output):")
        for inp in isolated_inputs:
            print(f"   • {inp}")
        print(f"\n💡 These inputs may need:")
        print(f"   1. Larger matching radius (currently 1200px)")
        print(f"   2. Missing polylines in the SVG")
        print(f"   3. Different coordinate transforms")
    
    # Group paths by complexity
    if detailed_paths:
        simple_paths = [p for p in detailed_paths if len(p['intermediates']) == 0]
        complex_paths = [p for p in detailed_paths if len(p['intermediates']) > 0]
        
        print(f"\n📊 PATH COMPLEXITY:")
        print(f"   • Direct paths (no intermediates): {len(simple_paths)}")
        print(f"   • Complex paths (with intermediates): {len(complex_paths)}")
        
        if complex_paths:
            avg_intermediates = sum(len(p['intermediates']) for p in complex_paths) / len(complex_paths)
            print(f"   • Avg intermediates in complex paths: {avg_intermediates:.1f}")
    
    print(f"\n{'='*80}\n")

if __name__ == "__main__":
    main()
