import os
import streamlit as st
from google import genai
from google.genai import types
from data import DATA, YEAR_LABELS  # all modules live in data.py
from internship import render_internship_tab  # NEW

st.set_page_config(page_title="Student Guide", page_icon="🎓", layout="wide",
                   initial_sidebar_state="expanded")

# Change this if the model name is not available for your key
MODEL = "gemini-3.5-flash"

# ===== STYLE =====
st.markdown("""
<style>
.hero {
    padding: 1.6rem 1.8rem;
    border-radius: 18px;
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%);
    color: white;
    margin-bottom: 1rem;
}
.hero-title { font-size: 2rem; font-weight: 700; color: white; }
.hero p { margin: .4rem 0 0 0; opacity: .92; color: white; }
.chip {
    display: inline-block;
    padding: .35rem .8rem;
    margin: .25rem .35rem .25rem 0;
    border-radius: 999px;
    background: rgba(124, 58, 237, .15);
    border: 1px solid rgba(124, 58, 237, .45);
    font-size: .9rem;
}
</style>
""", unsafe_allow_html=True)


# ===== AI (Gemini) =====
def get_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["GEMINI_API_KEY"]  # from .streamlit/secrets.toml
    except Exception:
        return None


def build_context(major):
    d = DATA[major]
    lines = [f"Major: {major}"]
    for year, modules in d["years"].items():
        for mod in modules:
            lines.append(f"{YEAR_LABELS[year]} - {mod['module']}: {mod['explanation']} "
                         f"Career use: {mod['career_use']}")
    lines.append("Careers: " + "; ".join(d["careers"]))
    for skill, why, how in d["skills"]:
        lines.append(f"Extra skill (not taught at university): {skill} - why: {why} - how to learn: {how}")
    return "\n".join(lines)


def ask_ai(question, context):
    key = get_key()
    if not key:
        return "Missing GEMINI_API_KEY. Set it in the terminal or in .streamlit/secrets.toml."
    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model=MODEL,
            contents=question,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You help new university students understand their major. "
                    "Answer ONLY using the data below. If the answer is not in the data, "
                    "say you do not have that information. "
                    "Reply in the same language as the question, short and simple.\n\n"
                    "DATA:\n" + context
                ),
                max_output_tokens=900,
            ),
        )
        return response.text
    except Exception as e:
        return f"AI error: {e}"


# ===== SIDEBAR (all the controls and the form) =====
if "answer" not in st.session_state:
    st.session_state.answer = None

with st.sidebar:
    st.markdown("## 🎓 Student Guide")

    major = st.selectbox("Step 1: Choose your major", list(DATA.keys()))
    d = DATA[major]
    total_modules = sum(len(mods) for mods in d["years"].values())

    c1, c2 = st.columns(2)
    c1.metric("Years", len(d["years"]))
    c2.metric("Modules", total_modules)

    year_choice = st.selectbox(
        "Step 2: Show a year",
        ["All years"] + list(d["years"].keys()),
        format_func=lambda y: y if y == "All years" else YEAR_LABELS[y],
    )
    expand_all = st.checkbox("Expand all years", value=False)

    st.divider()
    st.markdown("### 🤖 Step 3: Ask the AI")

    all_modules = ["Any question"] + [
        f"{YEAR_LABELS[y]}: {mod['module']}" for y, mods in d["years"].items() for mod in mods
    ]

    with st.form("ask_form"):
        picked = st.selectbox("Module (optional)", all_modules)
        q = st.text_area("Your question", placeholder="Why do I study this? What jobs use it?", height=100)
        submitted = st.form_submit_button("Ask")

    explain = st.button("✨ Explain this major")

    if submitted:
        if q.strip():
            full_q = q if picked == "Any question" else f"About the module '{picked}': {q}"
            with st.spinner("Thinking..."):
                text = ask_ai(full_q, build_context(major))
            st.session_state.answer = {"major": major, "title": q.strip(), "text": text}
        else:
            st.warning("Write a question first.")

    if explain:
        with st.spinner("Thinking..."):
            text = ask_ai(
                "Explain this major to a new student: what the 5 years look like, "
                "why each module matters for a career, and what jobs it leads to.",
                build_context(major))
        st.session_state.answer = {"major": major, "title": "Explain this major", "text": text}

# ===== MAIN PAGE =====
st.markdown(f"""
<div class="hero">
  <div class="hero-title">🎓 {major}</div>
  <p>5 years, {total_modules} modules: what you study, why it matters, and what you can do after graduating.</p>
</div>
""", unsafe_allow_html=True)
st.caption("Source: " + d["source"])

ans = st.session_state.answer
if ans:
    with st.container(border=True):
        st.markdown("#### 🤖 AI answer")
        st.caption(f"{ans['major']} · {ans['title']}")
        st.write(ans["text"])
        if st.button("Clear answer"):
            st.session_state.answer = None
            st.rerun()

tab1, tab2, tab3, tab4 = st.tabs(
    ["📖 Years and modules", "🚀 Extra skills", "💼 Careers", "🧭 Internship plan"])  # NEW

with tab1:
    years_to_show = list(d["years"].keys()) if year_choice == "All years" else [year_choice]
    for year in years_to_show:
        modules = d["years"][year]
        opened = expand_all or year_choice != "All years"
        with st.expander(f"{YEAR_LABELS[year]} · {len(modules)} modules", expanded=opened):
            cols = st.columns(2)
            for i, mod in enumerate(modules):
                with cols[i % 2]:
                    with st.container(border=True):
                        st.markdown(f"**{mod['module']}**")
                        st.write(f"📚 **What you study:** {mod['explanation']}")
                        st.write(f"💼 **Why it matters:** {mod['career_use']}")

with tab2:
    st.write("Skills the university does not teach. Learn them on your own:")
    cols = st.columns(2)
    for i, (skill, why, how) in enumerate(d["skills"]):
        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(f"**🚀 {skill}**")
                st.write(f"**Why it matters:** {why}")
                st.write(f"**How to learn:** {how}")

with tab3:
    st.subheader("What can you do after graduating?")
    chips = "".join(f'<span class="chip">{c}</span>' for c in d["careers"])
    st.markdown(chips, unsafe_allow_html=True)

# NEW
with tab4:
    render_internship_tab(major, d, YEAR_LABELS, build_context, get_key, MODEL)
