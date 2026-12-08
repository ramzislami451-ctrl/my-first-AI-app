import streamlit as st
from google import genai
from google.genai import types


def _instruction(language):
    return (
        "You help a university student prepare for an internship. "
        "For the academic part, use ONLY the modules, extra skills and careers in the data below; "
        "never invent modules. Modules from years after the student's current year are upcoming: "
        "mention only the ones worth previewing. "
        "You may add general practical advice (CV, portfolio, interview, types of organisations), "
        "but keep it generic: do not invent company names, contacts or links. "
        f"Write the answer in {language}, short and simple, with these headings: "
        "1) Modules to review 2) Skills to add before the internship "
        "3) What to prepare (CV, project, questions to ask) "
        "4) Types of organisations to target 5) A 4-week action plan."
    )


def _generate(question, context, language, key, model):
    if not key:
        return "Missing GEMINI_API_KEY. Set it in the terminal or in .streamlit/secrets.toml."
    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model=model,
            contents=question,
            config=types.GenerateContentConfig(
                system_instruction=_instruction(language) + "\n\nDATA:\n" + context,
                max_output_tokens=1500,
            ),
        )
        return response.text
    except Exception as e:
        return f"AI error: {e}"


def render_internship_tab(major, d, year_labels, build_context, get_key, model):
    """Draws the whole internship-plan tab. Call it inside `with tab4:`."""
    if "plan" not in st.session_state:
        st.session_state.plan = None

    st.subheader("Plan your internship")
    st.write("Tell us where you are and what you want. "
             "The AI builds a plan from your major's modules and skills.")

    with st.form("internship_form"):
        f1, f2 = st.columns(2)
        with f1:
            current_year = st.selectbox(
                "Your current year",
                list(d["years"].keys()),
                format_func=lambda y: year_labels[y],
            )
            internship_type = st.selectbox(
                "Type of internship",
                ["Observation internship (discovery)",
                 "Technical internship",
                 "End-of-studies internship (PFE)"],
            )
        with f2:
            target = st.selectbox("Career you aim for", ["Not sure yet"] + list(d["careers"]))
            language = st.selectbox("Plan language", ["العربية", "Français", "English"])
        submitted = st.form_submit_button("Build my plan")

    if submitted:
        question = (
            f"I am in {year_labels[current_year]} of {major}. "
            f"I am looking for: {internship_type}. "
            f"Target career: {target}. "
            "Build my internship preparation plan."
        )
        with st.spinner("Building your plan..."):
            text = _generate(question, build_context(major), language, get_key(), model)
        st.session_state.plan = {
            "major": major,
            "title": f"{year_labels[current_year]} · {internship_type} · {target}",
            "text": text,
        }

    plan = st.session_state.plan
    if plan:
        with st.container(border=True):
            st.markdown("#### 🧭 Your internship plan")
            st.caption(f"{plan['major']} · {plan['title']}")
            st.write(plan["text"])
            if st.button("Clear plan"):
                st.session_state.plan = None
                st.rerun()
