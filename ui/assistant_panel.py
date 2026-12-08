"""Smart Assistant panel — rule-based helper (no ML, no external service).

Shown as an expander on the Dashboard. Suggested questions are buttons;
each runs a real query over the user's own data. Free text is matched
by keyword intent in services/assistant_service.py.
"""
import pandas as pd
import streamlit as st
from html import escape as _escape
from services import assistant_service


def render(db_path, user):
    with st.expander("💬 Smart Assistant — rule-based helper (no ML, no external service)", expanded=False):
        st.caption("Ask about your own inventory data. Answers come only from your saved products, purchases and sales — nothing is guessed or forecast.")
        cols = st.columns(2)
        for i, q in enumerate(assistant_service.SUGGESTED_QUESTIONS):
            if cols[i % 2].button(q, key=f"asst_{i}", use_container_width=True):
                st.session_state["assistant_answer"] = assistant_service.answer(db_path, user["id"], q)
                st.session_state["assistant_question"] = q
        question = st.text_input("Or type your own question", key="assistant_question_input",
                                 placeholder="e.g. What is dead stock?")
        if st.button("Ask", key="assistant_ask", use_container_width=True) and question.strip():
            st.session_state["assistant_answer"] = assistant_service.answer(db_path, user["id"], question)
            st.session_state["assistant_question"] = question
        ans = st.session_state.get("assistant_answer")
        if ans:
            st.markdown(f"**Q:** {_escape(st.session_state.get('assistant_question', ''))}")
            st.info(ans["answer_text"])
            st.caption(f"Source: {ans['source']}")
            if ans.get("table_rows"):
                st.dataframe(pd.DataFrame(ans["table_rows"]), use_container_width=True, hide_index=True)
