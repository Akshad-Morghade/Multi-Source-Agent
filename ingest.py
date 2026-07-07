import os
import shutil
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

def ingest_data():
    db_dir = "./agent_chroma_db"
    if os.path.exists(db_dir):
        print(f"Cleaning up existing vector database directory at {db_dir}...")
        try:
            shutil.rmtree(db_dir)
        except Exception as e:
            print(f"Warning: could not delete {db_dir} directory: {e}")
        
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    documents = [
        Document(
            page_content="Under the corporate refund and return guidelines, customers can request a full refund within 14 days of purchase. The refund will be credited to the original payment method within 5-7 business days.",
            metadata={"source": "Return Policy Manual", "chapter": "Refund Timelines"}
        ),
        Document(
            page_content="If a customer requests an account exchange value or replacement but the retail box seal is broken, a standard 15% restocking fee is deducted from the return credit. The item must still be returned with its original accessories.",
            metadata={"source": "Return Policy Manual", "chapter": "Broken Box Seals and Exchanges"}
        ),
        Document(
            page_content="Standard delivery packages are shipped within 24 hours of order confirmation. Delivery to metro locations takes 2-3 business days, while non-metro regions can take up to 5-7 business days.",
            metadata={"source": "Shipping Guidelines", "chapter": "Delivery Timelines"}
        )
    ]
    
    print("Ingesting policy documents into Chroma database...")
    Chroma.from_documents(documents, embeddings, persist_directory=db_dir)
    print("Vector database ingestion completed successfully.")

if __name__ == "__main__":
    ingest_data()