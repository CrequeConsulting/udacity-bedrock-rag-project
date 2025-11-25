import streamlit as st
from bedrock_utils import query_knowledge_base, generate_response, valid_prompt

# -------------------- STREAMLIT UI --------------------

st.title("Bedrock RAG Chat – Heavy Machinery Assistant")

st.write(
    "Ask questions about the uploaded heavy machinery spec sheets. "
    "The app will:\n"
    "1) Check if your question is on-topic (heavy machinery only)\n"
    "2) Retrieve relevant chunks from the Knowledge Base\n"
    "3) Use a Bedrock LLM to answer using those chunks as context"
)

# ---------- SIDEBAR CONFIG ----------

st.sidebar.header("Configuration")

# [Unverified] Use the model IDs that actually work in **your** account.
# Make sure they are not labeled as "Legacy" in the Bedrock console.
model_id = st.sidebar.selectbox(
    "Select LLM Model",
    [
        "anthropic.claude-3-5-haiku-20241022-v1:0",
        "anthropic.claude-3-5-sonnet-20241022-v2:0",
        "anthropic.claude-sonnet-4-5-20250929-v1:0",
    ]
)

# IMPORTANT: Replace the default with your real KB ID (e.g. WJSJJX23UT)
kb_id = st.sidebar.text_input("Knowledge Base ID", "WJSJJX23UT").strip()

temperature = st.sidebar.select_slider(
    "Temperature (creativity)",
    options=[i / 10 for i in range(0, 11)],  # 0.0, 0.1, ..., 1.0
    value=0.3,
    help="Higher = more random/creative, lower = more deterministic."
)

top_p = st.sidebar.select_slider(
    "Top-p (nucleus sampling)",
    options=[i / 100 for i in range(1, 101)],  # 0.01–1.00
    value=0.9,
    help="Model will sample only from tokens whose cumulative probability <= top_p."
)

# ---------- CHAT HISTORY ----------

if "messages" not in st.session_state:
    st.session_state.messages = []

# Show previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------- CHAT INPUT ----------

prompt = st.chat_input("What would you like to know about the machines?")

if prompt:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 1) Validate prompt category
    if not valid_prompt(prompt, model_id):
        response = (
            "Your question seems to be outside the allowed topic (heavy machinery) "
            "or could not be validated. Please ask a question specifically about "
            "the machines or their specifications."
        )
        with st.chat_message("assistant"):
            st.markdown(response)
        st.session_state.messages.append({"role": "assistant", "content": response})
    else:
        # 2) Retrieve from Knowledge Base
        kb_results = query_knowledge_base(prompt, kb_id)

        if not kb_results:
            response = (
                "I couldn't find any relevant information in the Knowledge Base "
                "for that question. Please try rephrasing or asking about another "
                "machine or specification."
            )
            with st.chat_message("assistant"):
                st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
        else:
            # Build context from KB
            context_chunks = []
            sources = []

            for res in kb_results:
                text = res["content"]["text"]
                context_chunks.append(text)

                # Try to collect source info if available
                metadata = res.get("metadata", {})
                location = metadata.get("location") or metadata.get("source") or ""
                if location:
                    sources.append(location)

            context = "\n\n---\n\n".join(context_chunks)

            # 3) Call LLM with context + question
            full_prompt = (
                "You are a technical assistant for heavy machinery. "
                "Use ONLY the context below to answer the user's question. "
                "If the answer is not in the context, say you don't know.\n\n"
                f"Context:\n{context}\n\n"
                f"User question: {prompt}\n\n"
                "Answer in clear, concise language."
            )

            answer = generate_response(full_prompt, model_id, temperature, top_p)

            # Display assistant response
            with st.chat_message("assistant"):
                st.markdown(answer)

                if sources:
                    with st.expander("Sources used"):
                        for src in sources:
                            st.write(f"- {src}")

            st.session_state.messages.append({"role": "assistant", "content": answer})
