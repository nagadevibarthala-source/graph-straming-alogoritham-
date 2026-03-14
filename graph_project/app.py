from flask import Flask, jsonify, render_template_string
import random
import sys

app = Flask(__name__)

# --- CONFIGURATION & STATE ---
# This mimics the "Streaming Module" and "Algorithm Module"
graph_state = {

    "nodes": set(),
    "edges": [],
    "parent": {},  # For Union-Find (Connected Components)
    "num_components": 0
}

# --- CORE ALGORITHM: UNION-FIND ---
def find(i):
    if graph_state["parent"][i] == i:
        return i
    graph_state["parent"][i] = find(graph_state["parent"][i])
    return graph_state["parent"][i]

def union(u, v):
    root_u = find(u)
    root_v = find(v)
    if root_u != root_v:
        graph_state["parent"][root_u] = root_v
        graph_state["num_components"] -= 1
        return True
    return False

# --- ROUTES ---

@app.route('/')
def index():
    # The Frontend: HTML, CSS, and D3.js combined
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
    <title>Graph Streaming App</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        :root { --primary: #2563eb; --bg: #f8fafc; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: var(--bg); margin: 0; display: flex; flex-direction: column; height: 100vh; }
        header { background: #1e293b; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
        .container { display: flex; flex: 1; overflow: hidden; }
        #sidebar { width: 300px; background: white; border-right: 1px solid #e2e8f0; padding: 20px; display: flex; flex-direction: column; gap: 20px; }
        #viz { flex: 1; position: relative; background: white; margin: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); }
        .stat-card { background: #f1f5f9; padding: 15px; border-radius: 8px; border-left: 4px solid var(--primary); }
        .stat-val { font-size: 1.5rem; font-weight: bold; color: #1e293b; }
        .stat-label { font-size: 0.8rem; color: #64748b; text-transform: uppercase; }
        button { padding: 10px; cursor: pointer; border: none; border-radius: 6px; font-weight: 600; transition: 0.2s; }
        .btn-start { background: #22c55e; color: white; }
        .btn-stop { background: #ef4444; color: white; }
        .btn-reset { background: #64748b; color: white; }
        button:hover { opacity: 0.8; }
        svg { width: 100%; height: 100%; }
        .node { stroke: #fff; stroke-width: 1.5px; }
        .link { stroke: #cbd5e1; stroke-opacity: 0.6; }
    </style>
</head>
<body>
    <header>
        <div style="font-size: 1.2rem; font-weight: bold;">Graph Streaming Visualizer</div>
        <div id="status" style="color: #22c55e;">● System Ready</div>
    </header>

    <div class="container">
        <div id="sidebar">
            <div class="stat-card">
                <div class="stat-label">Total Nodes</div>
                <div class="stat-val" id="node-count">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total Edges</div>
                <div class="stat-val" id="edge-count">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Connected Components</div>
                <div class="stat-val" id="comp-count">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Approx. Memory Usage</div>
                <div class="stat-val" id="mem-usage">0 KB</div>
            </div>

            <hr style="width: 100%; border: 0; border-top: 1px solid #eee;">
            
            <button class="btn-start" onclick="toggleStream(true)">▶ Start Streaming</button>
            <button class="btn-stop" onclick="toggleStream(false)">◼ Stop</button>
            <button class="btn-reset" onclick="resetGraph()">↺ Reset</button>
        </div>

        <div id="viz">
            <svg id="canvas"></svg>
        </div>
    </div>

    <script>
        let nodes = [], links = [], interval = null;
        const width = 800, height = 600;
        const svg = d3.select("#canvas");
        
        const simulation = d3.forceSimulation(nodes)
            .force("link", d3.forceLink(links).id(d => d.id).distance(70))
            .force("charge", d3.forceManyBody().strength(-150))
            .force("center", d3.forceCenter(window.innerWidth/2 - 150, window.innerHeight/2 - 50));

        function updateViz() {
            const link = svg.selectAll(".link").data(links).join("line").attr("class", "link");
            const node = svg.selectAll(".node").data(nodes).join("circle")
                .attr("class", "node").attr("r", 8).attr("fill", d => d3.schemeTableau10[d.id % 10]);

            simulation.nodes(nodes);
            simulation.force("link").links(links);
            simulation.alpha(0.3).restart();

            simulation.on("tick", () => {
                link.attr("x1", d => d.source.x).attr("y1", d => d.source.y)
                    .attr("x2", d => d.target.x).attr("y2", d => d.target.y);
                node.attr("cx", d => d.x).attr("cy", d => d.y);
            });
        }

        async function getNextEdge() {
            try {
                const res = await fetch('/api/step');
                const data = await res.json();
                
                // Add new nodes to D3 array if they don't exist
                [data.new_edge.source, data.new_edge.target].forEach(id => {
                    if (!nodes.find(n => n.id === id)) nodes.push({id});
                });
                
                links.push({source: data.new_edge.source, target: data.new_edge.target});
                
                document.getElementById('node-count').innerText = data.metrics.nodes;
                document.getElementById('edge-count').innerText = data.metrics.edges;
                document.getElementById('comp-count').innerText = data.metrics.components;
                document.getElementById('mem-usage').innerText = data.metrics.memory + " KB";
                
                updateViz();
            } catch (e) { console.error("Stream error", e); }
        }

        function toggleStream(on) {
            if (on && !interval) interval = setInterval(getNextEdge, 800);
            else if (!on) { clearInterval(interval); interval = null; }
        }

        async function resetGraph() {
            toggleStream(false);
            await fetch('/api/reset', {method: 'POST'});
            nodes = []; links = [];
            svg.selectAll("*").remove();
            updateViz();
            ["node-count", "edge-count", "comp-count"].forEach(id => document.getElementById(id).innerText = "0");
        }
    </script>
</body>
</html>
    """)

@app.route('/api/step')
def step():
    # Simulate a stream of edges between nodes 0 and 30
    u, v = random.sample(range(30), 2)
    
    # 1. Update Nodes & Components
    for node in [u, v]:
        if node not in graph_state["nodes"]:
            graph_state["nodes"].add(node)
            graph_state["parent"][node] = node
            graph_state["num_components"] += 1
            
    # 2. Add Edge
    graph_state["edges"].append((u, v))
    
    # 3. Apply Streaming Algorithm (Incremental Components)
    union(u, v)
    
    # Calculate Memory (approximate)
    mem_kb = round(sys.getsizeof(graph_state["edges"]) / 1024, 2)

    return jsonify({
        "new_edge": {"source": u, "target": v},
        "metrics": {
            "nodes": len(graph_state["nodes"]),
            "edges": len(graph_state["edges"]),
            "components": graph_state["num_components"],
            "memory": mem_kb
        }
    })

@app.route('/api/reset', methods=['POST'])
def reset():
    graph_state["nodes"] = set()
    graph_state["edges"] = []
    graph_state["parent"] = {}
    graph_state["num_components"] = 0
    return jsonify({"status": "success"})

if __name__ == '__main__':
    print("🚀 Graph Streaming App running at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)