"""Deck Manager, Custom Card Creator, Note Importer, and Backup (Apple-inspired UI)."""

import streamlit as st

from src.database import CyberDatabase
from src.note_importer import generate_cards_with_gemini, parse_csv_upload, parse_delimited_text
from src.seed_data import TRACKS


def render_manage(db: CyberDatabase):
    tab1, tab2, tab3, tab4 = st.tabs(["New Card", "Import Notes", "Browse", "Backup"])

    with tab1:
        with st.form("add_card_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                track = st.selectbox("Track", TRACKS)
            with c2:
                card_type = st.selectbox("Type", ["flashcard", "cloze", "quiz", "command"])
            prompt = st.text_area("Prompt / Question", placeholder="For cloze cards, wrap the blank in {{word}}")
            answer = st.text_area("Answer / Command")
            options_raw = st.text_input("Quiz Options (comma-separated, quiz only)")
            explanation = st.text_area("Explanation (optional)")
            submitted = st.form_submit_button("Save Card", use_container_width=True, type="primary")
            if submitted:
                if not prompt.strip() or not answer.strip():
                    st.error("Prompt and Answer are required.")
                else:
                    opts = [o.strip() for o in options_raw.split(",") if o.strip()] if card_type == "quiz" else []
                    db.add_card({
                        "track": track,
                        "card_type": card_type,
                        "prompt": prompt.strip(),
                        "answer": answer.strip(),
                        "explanation": explanation.strip(),
                        "options": opts,
                    })
                    st.success("Card saved.")

    with tab2:
        imp_track = st.selectbox("Target Track", TRACKS, key="imp_track")
        st.markdown("**Quick Paste** (`Question | Answer | Explanation`)")
        raw_lines = st.text_area("One card per line", height=110, placeholder="What port is HTTPS? | 443 | TLS encrypted HTTP", label_visibility="collapsed")
        if st.button("Import Lines", use_container_width=True, type="primary"):
            parsed = parse_delimited_text(raw_lines, imp_track)
            for c in parsed:
                db.add_card(c)
            st.success(f"Imported {len(parsed)} cards.")

        st.divider()
        st.markdown("**CSV Upload** (`prompt, answer, explanation, track, card_type`)")
        up_file = st.file_uploader("Upload CSV", type=["csv"], label_visibility="collapsed")
        if up_file and st.button("Import CSV", use_container_width=True):
            parsed = parse_csv_upload(up_file.read(), imp_track)
            for c in parsed:
                db.add_card(c)
            st.success(f"Imported {len(parsed)} cards from CSV.")

        st.divider()
        st.markdown("**AI Flashcard Extractor** *(optional · uses `GEMINI_API_KEY`)*")
        notes_text = st.text_area("Paste study notes", height=110, key="ai_notes", label_visibility="collapsed")
        if st.button("Generate Flashcards with Gemini", use_container_width=True):
            try:
                generated = generate_cards_with_gemini(notes_text, imp_track, count=5)
                for c in generated:
                    db.add_card(c)
                st.success(f"Generated and saved {len(generated)} flashcards.")
            except Exception as e:
                st.error(f"Could not generate: {e}")

    with tab3:
        search = st.text_input("Search", placeholder="Filter by keyword, answer, or tag...", label_visibility="collapsed")
        cards = db.get_cards()
        if search:
            s = search.lower()
            cards = [c for c in cards if s in c["prompt"].lower() or s in c["answer"].lower() or s in c.get("tags", "").lower()]
        st.caption(f"{len(cards)} cards")
        for c in cards[:50]:
            with st.expander(f"[{c['card_type'].upper()}] {c['prompt'][:72]}"):
                st.caption(c["track"])
                st.write(f"**Answer:** {c['answer']}")
                if c.get("explanation"):
                    st.caption(c["explanation"])
                if st.button("Delete Card", key=f"del_{c['id']}"):
                    db.delete_card(c["id"])
                    st.rerun()

    with tab4:
        st.caption(f"Active storage: **{db.mode}**")
        st.download_button(
            "Download JSON Backup",
            data=db.export_backup_json(),
            file_name="cybergizmo_backup.json",
            mime="application/json",
            use_container_width=True,
            type="primary",
        )
