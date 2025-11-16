#!/usr/bin/env python3
"""
Test and compare all three line follower algorithms.
"""

from bs_parser import BeautifulSoupSVGParser
from line_follower import LineFollowerAnalyzer
from line_follower_v2 import ImprovedLineFollower
from line_follower_v3 import AdvancedLineFollower

def main():
    svg_file = "MEDIUM.XML"
    
    print(f"\n{'='*80}")
    print(f"LINE FOLLOWER ALGORITHM COMPARISON - {svg_file}")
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
    
    results = {}
    
    # Test V1
    print(f"\n{'='*80}")
    print("ALGORITHM V1 - ORIGINAL (Full Path Tracking)")
    print(f"{'='*80}")
    analyzer_v1 = LineFollowerAnalyzer(nodes, connections)
    mappings_v1 = analyzer_v1.trace_all_paths()
    summary_v1 = analyzer_v1.get_connectivity_summary()
    results['V1'] = {'mappings': mappings_v1, 'summary': summary_v1}
    
    # Test V2
    print(f"\n{'='*80}")
    print("ALGORITHM V2 - IMPROVED (Transparent Intermediates)")
    print(f"{'='*80}")
    analyzer_v2 = ImprovedLineFollower(nodes, connections)
    mappings_v2 = analyzer_v2.trace_all_paths()
    summary_v2 = analyzer_v2.get_connectivity_summary()
    results['V2'] = {'mappings': mappings_v2, 'summary': summary_v2}
    
    # Test V3
    print(f"\n{'='*80}")
    print("ALGORITHM V3 - ADVANCED (Multi-Strategy)")
    print(f"{'='*80}")
    analyzer_v3 = AdvancedLineFollower(nodes, connections)
    mappings_v3 = analyzer_v3.trace_all_paths()
    summary_v3 = analyzer_v3.get_connectivity_summary()
    results['V3'] = {'mappings': mappings_v3, 'summary': summary_v3}
    
    # Comparison
    print(f"\n{'='*80}")
    print("DETAILED COMPARISON")
    print(f"{'='*80}")
    
    print(f"\n📊 CONNECTIVITY METRICS:")
    print(f"{'Metric':<40} {'V1 (Original)':<20} {'V2 (Improved)':<20} {'V3 (Advanced)'}")
    print(f"{'-'*100}")
    
    metrics = [
        ('Total Paths Found', 'total_mappings'),
        ('Connected Inputs', 'inputs_with_outputs'),
        ('Connectivity Rate (%)', 'connectivity_rate'),
        ('Reachable Outputs', 'outputs_with_inputs'),
        ('Avg Path Length', 'avg_path_length')
    ]
    
    for label, key in metrics:
        v1_val = results['V1']['summary'].get(key, 0)
        v2_val = results['V2']['summary'].get(key, 0)
        v3_val = results['V3']['summary'].get(key, 0)
        
        if key == 'avg_path_length':
            print(f"{label:<40} {v1_val:.2f}{'':<18} {v2_val:.2f}{'':<18} {v3_val:.2f}")
        elif 'Connected' in label or 'Reachable' in label:
            total_inputs = results['V1']['summary']['total_inputs']
            total_outputs = results['V1']['summary']['total_outputs']
            denom = total_inputs if 'Input' in label else total_outputs
            print(f"{label:<40} {v1_val}/{denom}{'':<18} {v2_val}/{denom}{'':<18} {v3_val}/{denom}")
        else:
            print(f"{label:<40} {v1_val:<20} {v2_val:<20} {v3_val}")
    
    print(f"\n{'='*80}")
    print("WINNER ANALYSIS")
    print(f"{'='*80}")
    
    # Determine winner
    v1_paths = len(results['V1']['mappings'])
    v2_paths = len(results['V2']['mappings'])
    v3_paths = len(results['V3']['mappings'])
    
    max_paths = max(v1_paths, v2_paths, v3_paths)
    winners = []
    if v1_paths == max_paths:
        winners.append('V1')
    if v2_paths == max_paths:
        winners.append('V2')
    if v3_paths == max_paths:
        winners.append('V3')
    
    print(f"\n🏆 MOST PATHS FOUND: {', '.join(winners)} ({max_paths} paths)")
    
    v1_conn = results['V1']['summary'].get('connectivity_rate', 0)
    v2_conn = results['V2']['summary'].get('connectivity_rate', 0)
    v3_conn = results['V3']['summary'].get('connectivity_rate', 0)
    
    max_conn = max(v1_conn, v2_conn, v3_conn)
    print(f"🎯 BEST CONNECTIVITY: {max_conn}%")
    
    if v3_paths >= v2_paths and v3_paths >= v1_paths:
        print(f"\n✅ RECOMMENDATION: Use V3 (Advanced Multi-Strategy)")
        print(f"   • Finds equal or more connections than other algorithms")
        print(f"   • Uses bidirectional search + forward BFS + reverse BFS")
        print(f"   • Best for complex diagrams with many intermediates")
    elif v2_paths >= v1_paths:
        print(f"\n✅ RECOMMENDATION: Use V2 (Transparent Intermediates)")
        print(f"   • Good balance of connectivity and clarity")
        print(f"   • Treats intermediates as transparent")
    else:
        print(f"\n⚠️  V1 finds more paths but may include indirect connections")
    
    print(f"\n{'='*80}\n")

if __name__ == "__main__":
    main()
