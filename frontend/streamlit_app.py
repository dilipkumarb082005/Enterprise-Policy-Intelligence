
import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Enterprise Policy Intelligence",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Enterprise Policy Intelligence")
st.write("Ask questions about enterprise policies using AI-powered RAG.")
st.divider()

# Upload policy document
st.header("📄 Upload Policy Document")

uploaded_file = st.file_uploader(
    "Choose a policy document",
    type=["txt", "pdf"]
)

category = st.selectbox(
    "Select policy category",
    ["HR", "IT", "Security", "Finance", "Compliance"]
)

if st.button("Upload Document"):
    if uploaded_file:
        try:
            response = requests.post(
                f"{API_URL}/documents/upload",
                files={
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue()
                    )
                },
                data={"category": category},
                timeout=120
            )

            if response.status_code == 200:
                result = response.json()
                st.success(result["message"])
                st.write(f"Chunks created: {result['chunks_created']}")
                st.write(f"Chunks stored: {result['chunks_stored']}")
            else:
                st.error(f"Document upload failed: {response.text}")

        except requests.exceptions.RequestException as e:
            st.error(f"Could not connect to the API: {e}")
    else:
        st.warning("Please choose a document.")

st.divider()

# Ask a policy question
st.header("🔍 Ask a Policy Question")

question = st.text_input(
    "Enter your question:",
    placeholder="How many days of annual leave can an employee take?"
)

if st.button("Ask"):
    if question.strip():
        try:
            response = requests.post(
                f"{API_URL}/query",
                json={"question": question.strip()},
                timeout=120
            )

            if response.status_code == 200:
                result = response.json()

                st.subheader("Answer")
                st.write(result["answer"])

                st.subheader("Sources")

                if result.get("sources"):
                    for source in result["sources"]:
                        source_text = (
                            f"📄 {source.get('document', 'Unknown')} | "
                            f"Category: {source.get('category', 'Unknown')} | "
                            f"Chunk: {source.get('chunk_number', 'N/A')}"
                        )

                        if source.get("page_number") is not None:
                            source_text += (
                                f" | 📖 Page: {source['page_number']}"
                            )

                        st.write(source_text)
                else:
                    st.write("No sources found.")

            else:
                st.error(f"API request failed: {response.text}")

        except requests.exceptions.RequestException as e:
            st.error(f"Could not connect to the API: {e}")
    else:
        st.warning("Please enter a question.")
