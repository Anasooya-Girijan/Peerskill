import re

DOMAINS = [
    "Linear Algebra and Calculus", "Engineering Physics", "Engineering Chemistry", 
    "Engineering Mechanics", "Engineering Graphics", "Basics of Civil Engineering", 
    "Basics of Mechanical Engineering", "Basics of Electrical Engineering", 
    "Basics of Electronics Engineering", "Vector Calculus, Differential Equations and Transforms", 
    "Programming in C", "Design and Engineering", "Partial Differential Equations and Complex Analysis", 
    "Discrete Mathematical Structures", "Data Structures", "Logic System Design", 
    "Object Oriented Programming using Java", "Graph Theory", "Computer Organization and Architecture", 
    "Operating Systems", "Database Management Systems", "Formal Languages and Automata Theory", 
    "Computer Networks", "Microprocessors and Microcontrollers", "System Software", 
    "Compiler Design", "Design and Analysis of Algorithms", "Computer Graphics", 
    "Artificial Intelligence", "Distributed Computing", "Electrical Circuits", 
    "Electromagnetic Field Theory", "Electronic Devices and Circuits", "Signals and Systems", 
    "Electrical Machines", "Power Systems", "Linear Control Systems", "Power Electronics", 
    "Power System Analysis", "Electric Drives", "Network Theory", "Analog Circuits", 
    "Digital Electronics", "Electromagnetic Theory", "Analog Communication", 
    "Digital Signal Processing", "Engineering Geology", "Mechanics of Solids", 
    "Fluid Mechanics", "Structural Analysis", "Geotechnical Engineering", 
    "Transportation Engineering", "Environmental Engineering", "Design of Concrete Structures", 
    "Fluid Mechanics and Machinery", "Metallurgy and Material Science", 
    "Engineering Thermodynamics", "Manufacturing Technology", 
    "Probability, Statistics and Numerical Methods", "Heat Transfer", 
    "Machine Design", "Industrial Engineering", "Machine Learning"
]

DOMAIN_KEYWORDS = {
    # Mathematics
    "Linear Algebra and Calculus": ["matrix", "eigenvalue", "vector space", "integration", "differentiation", "limit", "derivative", "integral", "rank", "determinant", "chain rule", "calculus", "slope", "minima", "maxima", "continuity"],
    "Vector Calculus, Differential Equations and Transforms": ["vector field", "divergence", "curl", "laplace transform", "fourier transform", "differential equation", "gradient", "partial derivative", "directional derivative", "jacobian"],
    "Partial Differential Equations and Complex Analysis": ["pde", "cauchy-riemann", "harmonic function", "residue theorem", "complex integration", "analyticity"],
    "Discrete Mathematical Structures": ["set theory", "propositional logic", "predicate logic", "combinatorics", "induction", "boolean algebra", "relation"],
    "Graph Theory": ["vertex", "edge", "directed graph", "clique", "planar", "isomorphism", "tree", "path", "cycle", "connectivity"],
    "Probability, Statistics and Numerical Methods": ["probability", "distribution", "variance", "standard deviation", "regression", "hypothesis", "error", "newton-raphson"],

    # CS Core
    "Programming in C": ["pointer", "array", "function", "struct", "malloc", "recursion", "loops", "variables", "c program", "printf", "scanf"],
    "Object Oriented Programming using Java": ["class", "object", "inheritance", "polymorphism", "encapsulation", "interface", "jvm", "exception", "abstract", "java", "constructor"],
    "Data Structures": ["linked list", "stack", "queue", "tree", "graph", "heap", "hashing", "node", "binary", "sorting", "searching", "traversal", "mergesort", "quicksort", "bubblesort", "array", "linkedlist", "binarytree", "binarysearch"],
    "Logic System Design": ["gate", "flip-flop", "multiplexer", "decoder", "k-map", "boolean", "circuit", "counter", "register"],
    "Computer Organization and Architecture": ["cpu", "register", "cache", "pipelining", "instruction set", "alu", "bus", "microarchitecture", "ram", "rom"],
    "Operating Systems": ["process", "thread", "scheduling", "deadlock", "memory management", "paging", "segmentation", "file system", "semaphore", "kernel"],
    "Database Management Systems": ["sql", "normalization", "transaction", "acid", "indexing", "joins", "primary key", "foreign key", "rdbms", "nosql", "database"],
    "Formal Languages and Automata Theory": ["automata", "turing machine", "cfg", "context free grammar", "regular expression", "nfa", "dfa", "pumping lemma"],
    "Computer Networks": ["tcp", "ip", "osi model", "routing", "switching", "http", "dns", "lan", "wan", "packet", "layer", "socket"],
    "System Software": ["assembler", "loader", "linker", "macro", "compiler", "operating system foundation"],
    "Compiler Design": ["lexical analysis", "syntax analysis", "parsing", "intermediate code", "code generation", "optimization", "tokenizer"],
    "Design and Analysis of Algorithms": ["time complexity", "space complexity", "big o", "dynamic programming", "greedy", "sorting", "searching", "recurrence", "asymptotic", "divide and conquer", "mergesort", "quicksort", "binarysearch", "backtracking", "np-hard", "np-complete", "p vs np"],
    "Artificial Intelligence": ["search", "heuristic", "logic", "agent", "expert system", "knowledge representation", "nlp", "robotics", "inference"],
    "Machine Learning": ["regression", "classification", "clustering", "deep learning", "svm", "random forest", "dataset", "training", "neural network", "overfitting", "tensor"],
    "Distributed Computing": ["distributed system", "cloud", "parallel computing", "replication", "consistency", "message passing", "scaling"],

    # Physics & Electronics (Branch specific)
    "Engineering Physics": ["oscillation", "laser", "fiber optics", "quantum", "semiconductor", "optics", "relativity", "electromagnetics", "wave", "waveguide"],
    "Engineering Chemistry": ["polymer", "corrosion", "water treatment", "electrochemical", "nanomaterial", "spectroscopy", "fuel", "hardness", "electrode"],
    "Engineering Mechanics": ["force", "moment", "friction", "centroid", "inertia", "kinematics", "dynamics", "statics", "truss"],
    "Basics of Electronics Engineering": ["diode", "transistor", "rectifier", "amplifier", "bjt", "mosfet", "junction", "p-n", "op-amp"],
    "Electronic Devices and Circuits": ["current", "voltage", "resistance", "transistor biasing", "junction field", "v-i characteristics"],
    "Signals and Systems": ["convolution", "fourier", "z-transform", "sampling", "impulse", "lti system", "stability", "causality"],
    "Analog Circuits": ["feedback", "amplifier", "oscillator", "tuned circuit", "multivibrator", "voltage regulator"],
    "Digital Electronics": ["logic gate", "number system", "minimization", "vlsi", "fpga", "hdl", "verilog"],
    "Analog Communication": ["amplitude modulation", "frequency modulation", "phase modulation", "noise", "transmitter", "receiver", "spectrum"],
    "Digital Signal Processing": ["fft", "ifr", "fir filter", "discrete fourier transform", "windowing", "bilinear"],
    
    # Electrical (Branch specific)
    "Basics of Electrical Engineering": ["transformer", "d.c. motor", "induction motor", "generation", "transmission", "distribution", "relay", "alternator"],
    "Electrical Circuits": ["kvl", "kcl", "thevenin", "norton", "superposition", "mesh analysis", "nodal analysis", "impedance", "reactance"],
    "Electromagnetic Field Theory": ["maxwell", "gauss", "biot-savart", "faraday", "electrostatics", "magnetostatics", "poynting"],
    "Electrical Machines": ["dc generator", "synchronous motor", "torque", "slip", "winding", "armature", "stator", "rotor"],
    "Power Systems": ["power plant", "fault", "load flow", "stability", "switchgear", "insulator", "corona"],
    "Linear Control Systems": ["root locus", "bode plot", "nyquist", "state space", "transfer function", "feedback control"],
    "Power Electronics": ["scr", "thyristor", "converter", "inverter", "chopper", "switching"],
    
    # Mechanical (Branch specific)
    "Engineering Graphics": ["projection", "orthographic", "isometric", "section", "development", "solid", "plane", "drawing"],
    "Basics of Mechanical Engineering": ["engine", "turbine", "refrigeration", "pump", "casting", "welding", "gear", "clutch", "brake"],
    "Engineering Thermodynamics": ["entropy", "enthalpy", "otto cycle", "diesel cycle", "rankine", "laws of thermodynamics", "thermodynamics", "first law", "second law", "steam", "gas"],
    "Metallurgy and Material Science": ["crystal structure", "phase diagram", "heat treatment", "alloy", "steel", "hardness", "fracture"],
    "Fluid Mechanics": ["pressure", "buoyancy", "viscosity", "bernoulli", "reynolds", "flow", "boundary layer"],
    "Manufacturing Technology": ["lathe", "milling", "shaping", "grinding", "cnc", "metal cutting", "forming"],
    "Heat Transfer": ["conduction", "convection", "radiation", "heat exchanger", "nusselt", "prandtl"],
    "Machine Design": ["stress", "strain", "fatigue", "shaft", "bearing", "rivet", "bolt", "linkage"],

    # Civil (Branch specific)
    "Basics of Civil Engineering": ["surveying", "cement", "concrete", "foundation", "brick", "masonry", "levelling", "total station"],
    "Engineering Geology": ["rock", "mineral", "earthquake", "weathering", "stratigraphy", "groundwater"],
    "Mechanics of Solids": ["bending", "shearing", "torsion", "column", "deflection", "eular theory", "mohr circle"],
    "Geotechnical Engineering": ["soil mechanics", "bearing capacity", "permeability", "consolidation", "slope", "earth pressure"],
    "Structural Analysis": ["indeterminate structure", "slope deflection", "matrix method", "influence line", "arch"],
    "Transportation Engineering": ["pavement", "highway", "traffic", "geometric design", "railway", "airport"],
    "Environmental Engineering": ["pollution", "waste water", "air quality", "sewage", "disposal", "sustainability"],
    "Design of Concrete Structures": ["rcc", "beam", "slab", "footing", "pre-stressed", "tension member"],
}

def identify_domain(text):
    """
    Identifies the single best domain from the BTech subject list found in the text.
    Uses subject names and a comprehensive technical keyword dictionary for accuracy.
    Returns exactly one subject or 'General'.
    """
    if not text:
        return "General"

    text_lower = text.lower()
    domain_scores = {}
    
    # 1. Check against full Subject Names
    for domain in DOMAINS:
        domain_lower = domain.lower()
        score = 0
        
        # Exact exact phrase match gets high score
        if domain_lower in text_lower:
            score += 50 # Strongly intentional
            
        # Match individual words from the title (at least 4 chars to avoid 'and', 'the', etc)
        words = domain_lower.split()
        for word in words:
            if len(word) > 3 and re.search(r'\b' + re.escape(word.lower()) + r'\b', text_lower):
                score += 5
                
        if score > 0:
            domain_scores[domain] = score
            
    # 2. Check against Technical Keywords
    for domain, keywords in DOMAIN_KEYWORDS.items():
        # Match against DOMAINS list to ensure consistency
        if domain not in DOMAINS: continue
        
        current_score = domain_scores.get(domain, 0)
        keyword_hits = 0
        
        for kw in keywords:
            # Use word boundaries for keywords to avoid partial matches
            if re.search(r'\b' + re.escape(kw.lower()) + r'\b', text_lower):
                keyword_hits += 1
                
        if keyword_hits > 0:
            # Heavy weighting for domain-specific technical terms
            # Score = count * weight + current_score
            domain_scores[domain] = current_score + (keyword_hits * 15)
            
    # 3. Heuristic Pattern Matching (Special cases)
    # Math Pattern: variable=value or variable^power
    math_patterns = [r'[a-z]\^?\d+', r'[a-z]\s*=\s*[a-z0-9]', r'd[a-z]/d[a-z]']
    for pattern in math_patterns:
        if re.search(pattern, text_lower):
            # Bump Calculus/Math domains if math symbols found
            math_domains = ["Linear Algebra and Calculus", "Vector Calculus, Differential Equations and Transforms"]
            for md in math_domains:
                domain_scores[md] = domain_scores.get(md, 0) + 20

    if not domain_scores:
        return "General"
        
    # Sort by score descending and return the top match
    sorted_found = sorted(domain_scores.items(), key=lambda x: x[1], reverse=True)
    
    # Accuracy check: if the best score is very low, consider it general
    if sorted_found[0][1] < 10:
        return "General"
        
    return sorted_found[0][0]
