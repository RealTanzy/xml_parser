"""Test the updated segment-based parser"""

from bs_parser import BeautifulSoupSVGParser

# Read the XML file
with open('MEDIUM.XML', 'r') as f:
    svg_content = f.read()

# Parse
parser = BeautifulSoupSVGParser()
nodes, connections = parser.parse_svg(svg_content)

print("\n" + "="*80)
print("FINAL RESULTS")
print("="*80)

# Count node types
input_nodes = {k: v for k, v in nodes.items() if v['type'] == 'input'}
output_nodes = {k: v for k, v in nodes.items() if v['type'] == 'output'}
block_nodes = {k: v for k, v in nodes.items() if v['type'] == 'intermediate'}

print(f"\n📊 Node Summary:")
print(f"   Inputs: {len(input_nodes)}")
print(f"   Outputs: {len(output_nodes)}")
print(f"   Blocks: {len(block_nodes)}")

# Check DC and SNA blocks specifically
print(f"\n🔍 Checking key blocks:")
for node_id, node in block_nodes.items():
    if node['label'] in ['DC', 'SNA']:
        # Count incoming and outgoing connections
        incoming = [c for c in connections if c['to'] == node_id]
        outgoing = [c for c in connections if c['from'] == node_id]
        
        print(f"   {node['label']} at ({node['x']:.0f}, {node['y']:.0f}):")
        print(f"      Incoming: {len(incoming)} connections")
        print(f"      Outgoing: {len(outgoing)} connections")
        
        if outgoing:
            print(f"      ✅ Has outgoing connections!")
            for conn in outgoing[:3]:  # Show first 3
                to_node = nodes[conn['to']]
                print(f"         → {to_node['label']} ({conn['type']})")
        else:
            print(f"      ⚠️  NO outgoing connections")

# Calculate connectivity
connected_inputs = set()
for conn in connections:
    from_node = nodes[conn['from']]
    if from_node['type'] == 'input':
        connected_inputs.add(conn['from'])

connectivity = len(connected_inputs) / len(input_nodes) * 100 if input_nodes else 0

print(f"\n📈 Connectivity:")
print(f"   Connected inputs: {len(connected_inputs)}/{len(input_nodes)} ({connectivity:.1f}%)")
print(f"   Total connections: {len(connections)}")

# Show connection types
conn_types = {}
for conn in connections:
    conn_type = conn.get('type', 'unknown')
    conn_types[conn_type] = conn_types.get(conn_type, 0) + 1

print(f"\n   Connection types:")
for conn_type, count in sorted(conn_types.items()):
    print(f"      {conn_type}: {count}")

