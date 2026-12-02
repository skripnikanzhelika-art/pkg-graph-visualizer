"""Dependency graph visualizer for PyPI packages."""
import yaml
import urllib.request
import json
from graphviz import Digraph


def load_config():
    """Load and print configuration from YAML."""
    with open("config.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    
    print("--- Параметры (ключ-значение) ---")
    for key, value in cfg.items():
        print(f"{key}: {value}")
    
    if not cfg.get("package_name"):
        raise ValueError("Ошибка: Не указано имя пакета в config.yaml")
    return cfg


def get_dependencies(pkg_name, repo_url):
    """Fetch dependencies from PyPI JSON API."""
    url = f"{repo_url}/{pkg_name}/json"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode())
        
        requires = data['info'].get('requires_dist')
        if not requires:
            return []
        
        deps = []
        for req in requires:
            name_part = req.split(' ')[0]
            clean_name = name_part.split(';')[0].split('[')[0]
            deps.append(clean_name.strip().lower())
        return deps
    except Exception:
        return []


def get_test_dependencies(pkg, filepath):
    """Read dependencies from local file for testing."""
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            if ":" in line:
                name, deps_str = line.strip().split(":")
                if name.strip() == pkg:
                    return [d.strip() for d in deps_str.split(",") if d.strip()]
    return []


def build_graph(root_pkg, cfg):
    """Build dependency graph using iterative DFS."""
    graph = {}
    visited = set()
    stack = [(root_pkg, 0)]
    
    while stack:
        pkg, depth = stack.pop()
        
        if pkg in visited or depth >= cfg['max_depth']:
            continue
        
        visited.add(pkg)
        
        if cfg.get('test_mode') and cfg.get('test_file'):
            deps = get_test_dependencies(pkg, cfg['test_file'])
        else:
            deps = get_dependencies(pkg, cfg['repo_url'])
            
        graph[pkg] = deps
        
        for dep in deps:
            if dep not in visited:
                stack.append((dep, depth + 1))
                
    return graph


def get_reverse_dependencies(graph, target_pkg):
    """Find packages that depend on the target package."""
    reverse = []
    for pkg, deps in graph.items():
        if target_pkg in deps:
            reverse.append(pkg)
    return reverse


def visualize(graph, output_file):
    """Generate text DOT description and render SVG."""
    print("\n--- Текстовое описание графа (Graphviz) ---")
    print("digraph G {")
    for pkg, deps in graph.items():
        for dep in deps:
            if dep in graph:
                print(f'    "{pkg}" -> "{dep}";')
    print("}")
    
    try:
        dot = Digraph(comment='Граф зависимостей', format='svg')
        for pkg, deps in graph.items():
            dot.node(pkg, pkg)
            for dep in deps:
                if dep in graph:
                    dot.edge(pkg, dep)
        dot.render(output_file.split('.')[0], cleanup=True)
        print(f"\nИзображение сохранено в {output_file}")
    except Exception:
        print("\n(Картинка не сохранена: Graphviz не установлен)")


def main():
    """Run the main program logic."""
    try:
        cfg = load_config()
        
        print(f"\nАнализ пакета: {cfg['package_name']}...")
        graph = build_graph(cfg['package_name'], cfg)
        
        print(f"\n--- Прямые зависимости {cfg['package_name']} ---")
        print(graph.get(cfg['package_name'], "Нет зависимостей"))
        
        print(f"\n--- Обратные зависимости ---")
        rev = get_reverse_dependencies(graph, cfg['package_name'])
        print(rev)
        
        visualize(graph, cfg['output_file'])
        
    except Exception as e:
        print(f"Ошибка: {e}")


if __name__ == "__main__":
    main()
