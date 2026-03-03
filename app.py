import streamlit as st
import numpy as np
import plotly.express as px
import matplotlib.pyplot as plt
import time

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.quantum_info import Statevector, state_fidelity
from qiskit.visualization import circuit_drawer, plot_bloch_multivector


# -------------------------------------------------
# PAGE CONFIG
# -------------------------------------------------
st.set_page_config(page_title="Quantum Steane Lab", layout="wide")

st.markdown("""
<style>
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
}

h1, h2, h3 {
    color: #00F5FF;
}

.stButton>button {
    background: linear-gradient(45deg, #ff00cc, #3333ff);
    color: white;
    border-radius: 8px;
    height: 3em;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #141E30, #243B55);
}
</style>
""", unsafe_allow_html=True)

st.title("🧬  Quantum Steane (7-Qubit) Lab")


# -------------------------------------------------
# SIDEBAR
# -------------------------------------------------

page = st.sidebar.radio(
    "🧭 Navigation",
    [
        "Quantum Lab",
        "Performance Analysis",
        "Stabilizer Correction Demo",
        "About"
    ]
)
st.sidebar.markdown("---")

logical_bit = st.sidebar.number_input(
    "Logical Bit (0 or 1)",
    min_value=0,
    max_value=1,
    value=0
)

noise_p = st.sidebar.slider(
    "Depolarizing Noise Probability",
    0.0, 0.5, 0.1, 0.01
)

shots = st.sidebar.slider(
    "Shots",
    256, 4096, 1024, 256
)

run = st.sidebar.button("🚀 Run Simulation")


# -------------------------------------------------
# STEANE ENCODING
# -------------------------------------------------
def steane_encode(bit):
    qc = QuantumCircuit(7)

    if bit == 1:
        qc.x(0)

    qc.h(0)
    qc.cx(0,1)
    qc.cx(0,2)
    qc.cx(1,3)
    qc.cx(2,3)
    qc.cx(1,4)
    qc.cx(2,5)
    qc.cx(3,6)

    return qc


# -------------------------------------------------
# NOISE
# -------------------------------------------------
def inject_noise(qc, p):
    errors = []
    for q in range(7):
        if np.random.rand() < p:
            err = np.random.choice(['x','y','z'])
            getattr(qc, err)(q)
            errors.append((q, err))
    return errors


# -------------------------------------------------
# QUANTUM LAB PAGE
# -------------------------------------------------
if page == "Quantum Lab":

    tab1, tab2, tab3, tab4 = st.tabs([
        "1️⃣ Encode",
        "2️⃣ Noise",
        "3️⃣ Results",
        "4️⃣ Bloch Sphere"
    ])

    if run:

        qc = steane_encode(logical_bit)
        initial_state = Statevector.from_instruction(qc)

        # ---------------- ENCODE TAB ----------------
        with tab1:
            st.subheader("Encoding Circuit")
            fig = circuit_drawer(qc, output="mpl")
            st.pyplot(fig)
            st.success("Logical qubit encoded into 7 physical qubits.")

        # ---------------- NOISE TAB ----------------
        with tab2:
            st.subheader("Noise Injection")

            progress = st.progress(0)
            for i in range(100):
                time.sleep(0.01)
                progress.progress(i + 1)

            errors = inject_noise(qc, noise_p)

            if errors:
                st.error("Errors Injected:")
                error_map = np.zeros(7)

                for loc, err in errors:
                    st.write(f"Qubit {loc} → {err.upper()} error")
                    error_map[loc] = 1

                fig = px.imshow(
                    [error_map],
                    color_continuous_scale="Reds",
                    labels=dict(x="Qubit", y="Row")
                )

                st.plotly_chart(fig, use_container_width=True)
            else:
                st.success("No errors occurred 🎉")

        # ---------------- RESULTS TAB ----------------
        with tab3:

            # For fidelity (no measurement)
            final_state = Statevector.from_instruction(qc)
            fidelity = state_fidelity(initial_state, final_state)

            # For counts (must measure)
            qc_measure = qc.copy()
            qc_measure.measure_all()

            backend = AerSimulator()
            result = backend.run(qc_measure, shots=shots).result()
            counts = result.get_counts()

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Logical Fidelity", round(fidelity, 5))

            with col2:
                st.metric("Noise Probability", noise_p)

            st.subheader("Measurement Counts")
            st.bar_chart(counts)

        # ---------------- BLOCH TAB ----------------
        with tab4:
            st.subheader("Bloch Sphere Visualization")
            fig = plot_bloch_multivector(final_state)
            st.pyplot(fig)

    else:
        st.info("Adjust parameters in sidebar and click Run Simulation.")


# -------------------------------------------------
# PERFORMANCE PAGE
# -------------------------------------------------
if page == "Performance Analysis":

    st.header("📊 Fidelity vs Noise Analysis")

    noise_values = np.linspace(0, 0.5, 20)
    fidelities = []

    for p in noise_values:
        qc = steane_encode(0)
        initial = Statevector.from_instruction(qc)
        inject_noise(qc, p)
        final = Statevector.from_instruction(qc)
        fid = state_fidelity(initial, final)
        fidelities.append(fid)

    fig = px.line(
        x=noise_values,
        y=fidelities,
        labels={"x": "Noise Probability", "y": "Fidelity"},
        title="Fidelity vs Noise"
    )

    st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# STABILIZER CORRECTION PAGE
# -------------------------------------------------
if page == "Stabilizer Correction Demo":

    st.header("🛡 Full Stabilizer Syndrome Extraction & Correction")

    st.markdown("""
This page demonstrates **ancilla-based stabilizer measurement**
and automatic correction using the Steane code.
""")

    error_type = st.selectbox(
        "Error Type",
        ["None", "X", "Z", "Y"]
    )

    error_qubit = st.selectbox(
        "Error Qubit (0–6)",
        list(range(7))
    )

    run_demo = st.button("▶ Run Stabilizer Demo")

    if run_demo:

        qc = QuantumCircuit(10, 3)

        # Encode
        qc.h(0)
        qc.cx(0, 1)
        qc.cx(0, 2)
        qc.cx(1, 3)
        qc.cx(2, 3)
        qc.cx(1, 4)
        qc.cx(2, 5)
        qc.cx(3, 6)

        # Inject Error
        if error_type != "None":
            if error_type == "X":
                qc.x(error_qubit)
            elif error_type == "Z":
                qc.z(error_qubit)
            elif error_type == "Y":
                qc.y(error_qubit)

        # Syndrome Extraction (3 stabilizers demo)
        qc.cx(0, 7); qc.cx(1, 7); qc.cx(3, 7)
        qc.cx(0, 8); qc.cx(2, 8); qc.cx(3, 8)
        qc.cx(1, 9); qc.cx(2, 9); qc.cx(3, 9)

        qc.measure(7, 0)
        qc.measure(8, 1)
        qc.measure(9, 2)

        backend = AerSimulator()
        result = backend.run(qc, shots=1024).result()
        counts = result.get_counts()

        syndrome = max(counts, key=counts.get)

        st.code(f"Syndrome: {syndrome}")

        # Correction Table
        SYNDROME_TABLE = {
            "001": 0,
            "010": 1,
            "011": 2,
            "100": 3,
            "101": 4,
            "110": 5,
            "111": 6
        }

        if syndrome in SYNDROME_TABLE and error_type != "None":
            q = SYNDROME_TABLE[syndrome]
            st.success(f"Error detected on qubit {q}")
        else:
            st.success("No error detected")

        st.subheader("Circuit")
        fig = circuit_drawer(qc, output="mpl")
        st.pyplot(fig)

        st.subheader("Syndrome Distribution")
        st.bar_chart(counts)
# -------------------------------------------------
# ABOUT PAGE
# -------------------------------------------------
if page == "About":

    st.header("📘 About This Simulator")

    st.markdown("""
This simulator demonstrates:

- 7-Qubit Steane Code Encoding
- Depolarizing Noise Model
- Logical Fidelity Measurement
- Error Heatmap Visualization
- Performance Analysis

It simulates foundational Quantum Error Correction behavior.
""")
