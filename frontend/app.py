import streamlit as st
import requests

API = "http://localhost:8000"

st.set_page_config(page_title="RAG Assistant", page_icon="📄", layout="wide")
st.title("📄 Document AI Assistant")

# ── Username ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("👤 User")
    username = st.text_input("Enter your username", placeholder="e.g. john").strip()

    if not username:
        st.warning("Enter a username to continue.")
        st.stop()

    st.divider()

    # ── Upload ────────────────────────────────────────────────────────────────
    st.header("📁 Upload Documents")
    uploaded_files = st.file_uploader("Upload PDF or TXT", type=["pdf", "txt"], accept_multiple_files=True)
    if uploaded_files and st.button("Upload & Index"):
        all_ok = True
        for uploaded_file in uploaded_files:
            with st.spinner(f"Processing {uploaded_file.name}..."):
                res = requests.post(
                    f"{API}/upload",
                    data={"username": username},
                    files={"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)},
                )
            if res.ok:
                st.success(res.json()["message"])
            else:
                st.error(f"{uploaded_file.name}: {res.json().get('detail', 'Upload failed.')}")
                all_ok = False
        if all_ok:
            st.rerun()

    st.divider()

    # ── Documents list ────────────────────────────────────────────────────────
    st.header("📚 Your Documents")
    docs_res = requests.get(f"{API}/documents/{username}")
    if docs_res.ok:
        docs = docs_res.json()
        if docs:
            for doc in docs:
                col1, col2 = st.columns([3, 1])
                col1.markdown(f"📄 **{doc['filename']}**")
                if col2.button("🗑️", key=f"del_{doc['filename']}"):
                    requests.delete(f"{API}/documents/{username}/{doc['filename']}")
                    st.rerun()
        else:
            st.info("No documents uploaded yet.")


# ── Load chat history ─────────────────────────────────────────────────────────
if "messages" not in st.session_state or st.session_state.get("loaded_user") != username:
    history_res = requests.get(f"{API}/history/{username}")
    st.session_state.messages = []
    st.session_state.loaded_user = username
    if history_res.ok:
        for item in history_res.json():
            st.session_state.messages.append({"role": "user", "content": item["query"]})
            st.session_state.messages.append({
                "role": "assistant",
                "content": item["answer"],
                "sources": item["sources"],
            })

# ── Chat display ──────────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("sources"):
            with st.expander("📎 View Sources"):
                for s in msg["sources"]:
                    st.markdown(
                        f"- **{s['filename']}** — Page {s['page']} *(relevance: {s['score']})*"
                    )

# ── Chat input ────────────────────────────────────────────────────────────────
if query := st.chat_input("Ask a question about your documents..."):
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            res = requests.post(f"{API}/chat", json={"username": username, "query": query})

        if res.ok:
            data = res.json()
            answer = data["answer"]
            sources = data["sources"]
            st.markdown(answer)
            if sources:
                with st.expander("📎 View Sources"):
                    for s in sources:
                        st.markdown(
                            f"- **{s['filename']}** — Page {s['page']} *(relevance: {s['score']})*"
                        )
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
            })
        else:
            err = "Something went wrong. Please try again."
            st.error(err)
            st.session_state.messages.append({"role": "assistant", "content": err, "sources": []})
