import io, base64
import networkx as nx
import matplotlib
matplotlib.use('Agg')  # ✅ Fix for Flask + Matplotlib threading issue
import matplotlib.pyplot as plt
from flask import Flask, render_template, request


app = Flask(__name__)

# =================== DFA Minimization with Step-by-Step Visualization ===================

def partition_refinement(states, alphabet, start_state, final_states, transitions):
    steps = []
    P = [set(final_states), set(states) - set(final_states)]
    W = [set(final_states)]
    steps.append([set(p) for p in P])  # save initial partition

    while W:
        A = W.pop()
        for c in alphabet:
            X = {s for s in states if transitions.get((s, c)) in A}
            new_P = []
            for Y in P:
                inter = Y & X
                diff = Y - X
                if inter and diff:
                    new_P.extend([inter, diff])
                    if Y in W:
                        W.remove(Y)
                        W.extend([inter, diff])
                    else:
                        if len(inter) <= len(diff):
                            W.append(inter)
                        else:
                            W.append(diff)
                else:
                    new_P.append(Y)
            if new_P != P:
                P = new_P
                steps.append([set(p) for p in P])
    return P, steps


def build_minimized_dfa(partitions, transitions, start_state, final_states, alphabet):
    new_states = [''.join(sorted(list(p))) for p in partitions]
    new_start = None
    for p in partitions:
        if start_state in p:
            new_start = ''.join(sorted(list(p)))
            break
    new_finals = [''.join(sorted(list(p))) for p in partitions if any(s in final_states for s in p)]
    new_transitions = {}
    for p in partitions:
        rep = next(iter(p))
        for a in alphabet:
            t = transitions.get((rep, a))
            if t:
                for q in partitions:
                    if t in q:
                        new_transitions[(''.join(sorted(list(p))), a)] = ''.join(sorted(list(q)))
                        break
    return new_states, new_start, new_finals, new_transitions


# =================== Visualization ===================

def draw_dfa(states, start, finals, transitions, title="DFA"):
    G = nx.DiGraph()
    for (s, a), t in transitions.items():
        G.add_edge(s, t, label=a)

    pos = nx.spring_layout(G, seed=42)
    colors = []
    for s in states:
        if s == start:
            colors.append("#8EEB8E")
        elif s in finals:
            colors.append("#FFEB80")
        else:
            colors.append("#A3C4F3")

    plt.figure(figsize=(7, 5))
    nx.draw(G, pos, with_labels=True, node_size=2000, node_color=colors,
            edgecolors='black', font_weight='bold', font_size=10)
    nx.draw_networkx_edge_labels(G, pos, edge_labels=nx.get_edge_attributes(G, 'label'),
                                 font_color='darkred', font_size=9)
    plt.title(title)
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.getvalue()).decode('utf-8')


# =================== Flask Routes ===================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/minimize', methods=['POST'])
def minimize():
    states = request.form['states'].replace(' ', '').split(',')
    alphabet = request.form['alphabet'].replace(' ', '').split(',')
    start_state = request.form['start_state'].strip()
    final_states = request.form['final_states'].replace(' ', '').split(',')

    transitions = {}
    for line in request.form['transitions'].split('\n'):
        parts = line.strip().split(',')
        if len(parts) == 3:
            s, a, t = [x.strip() for x in parts]
            transitions[(s, a)] = t

    # Original DFA
    original_image = draw_dfa(states, start_state, final_states, transitions, title="Original DFA")

    # Minimization process
    partitions, steps = partition_refinement(states, alphabet, start_state, final_states, transitions)

    step_images = []
    for i, p in enumerate(steps):
        step_states, step_start, step_finals, step_trans = build_minimized_dfa(p, transitions, start_state, final_states, alphabet)
        step_img = draw_dfa(step_states, step_start, step_finals, step_trans, title=f"Step {i+1} DFA")
        step_images.append((p, step_img))

    new_states, new_start, new_finals, new_transitions = build_minimized_dfa(partitions, transitions, start_state, final_states, alphabet)
    minimized_image = draw_dfa(new_states, new_start, new_finals, new_transitions, title="Final Minimized DFA")

    minimized = (len(states) == len(new_states))
    msg = "✅ DFA MINIMIZED!" if minimized else None

    return render_template('result.html',
                           original_image=original_image,
                           step_images=step_images,
                           minimized_image=minimized_image,
                           minimized_message=msg)


if __name__ == '__main__':
    app.run(debug=True)






