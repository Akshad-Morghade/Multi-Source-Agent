# 🛒 Multi-Source Customer Support Agent

An enterprise-grade e-commerce customer support assistant orchestrated using **LangGraph**, **Chroma Vector Database**, and **SQLite**. It intelligently routes customer inquiries into specific execution paths depending on their intent (checking order tracking history, consulting store policy manuals, or fallback handling for unrelated queries).

---

## 🌟 Key Features

* **🧠 Smart Intent Classifier Node:** Dynamically evaluates and classifies the user's intent into `KNOWLEDGE_BASE` (store policy RAG), `ACCOUNT_DATABASE` (SQLite query), or `OUT_OF_BOUNDS` (fallback).
* **🗄️ Relational Data Storage (SQLite):** Directly queries a local database (`ecommerce.db`) to retrieve orders, tracking numbers, and real-time status details when an order ID (e.g., `ORD-XXXXX`) is detected.
* **📚 Vector Database Search (Chroma RAG):** Searches unstructured policy guides (returns, refunds, box seals) using local HuggingFace embeddings (`all-MiniLM-L6-v2`) cached in `agent_chroma_db`.
* **⚖️ LLM Critic Verification:** Employs a semantic Critic node to audit the retrieved context and verify if it contains explicit facts that answer the user's query before returning it to the client.
* **💬 High-Quality Context Synthesis:** Synthesizes the retrieved info into structured Markdown lists while enforcing strict closed-book guardrails (e.g., avoiding hallucinated claims).

---

## 📐 System Architecture

The agent's state-routing logic is structured as follows:

```mermaid
graph TD
    User([💬 User Query]) --> Router[🧠 Intent Classifier]
    
    Router -- KNOWLEDGE_BASE --> KB[📚 Chroma Policy Retrieval]
    Router -- ACCOUNT_DATABASE --> DB[🗄️ SQLite Order Lookup]
    Router -- OUT_OF_BOUNDS --> Fallback[🛑 Fallback Node]
    
    KB --> Critic[⚖️ Critic Evaluator]
    DB --> Critic
    
    Critic -- Context Verified YES --> Gen[✍️ Markdown Generator]
    Critic -- Context Insufficient NO --> Fallback
    
    Gen --> End([🏁 Final Answer])
    Fallback --> End
```

---

## 📋 Prerequisites

* **Python:** Python 3.10 - 3.12 (standard virtual environment).
* **Groq API Key:** Required for LLM inference (configured in `.env` as `GROQ_API_KEY`).
* **Environment Variables:** Create a `.env` file in the root directory:
  ```env
  GROQ_API_KEY=gsk_your_groq_api_key_here
  ```

---

## 🔧 Installation & Database Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Akshad-Morghade/Multi-Source-Agent.git
   cd Multi-Source-Agent
   ```

2. **Set up a Virtual Environment & Install Dependencies:**
   ```powershell
   python -m venv agent_env
   .\agent_env\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Initialize the SQLite Database:**
   Seeds customer order records like `ORD-77166` into `ecommerce.db`.
   ```powershell
   python init_sqlite.py
   ```

4. **Ingest Store Policy Documents:**
   Embeds and stores the unstructured store policy manual into the Chroma vector database (`agent_chroma_db`).
   ```powershell
   python ingest.py
   ```

---

## 🚀 Running the Agent & Verification

Run the main file to execute the automated verification suite, testing the different routing lanes (SQL, Chroma RAG, and Fallback):

```powershell
python app.py
```

### Expected Output Structure:
```
=== SYSTEM RUNNING MULTI-SOURCE EXECUTION TARGETS ===

User: Can you look into our database logs and fetch the processing status of my order ORD-77166?
Agent: **Order Status:**
* Order ID: ORD-77166
* Order Name: Aarav Sharma
* Order Date: 2026-06-25
* Order Status: Processing
* Order Item: Premium Leather Boots
* Tracking Number: TRK987654321
* Order Amount: INR 4999
Sources: ['Relational Server -> Table: customer_orders, Primary Key: ORD-77166']
```

---

## 📁 Repository Structure

```
├── app.py               # LangGraph workflow compilation & verification
├── ingest.py            # Script to parse and ingest RAG documentation
├── init_sqlite.py       # Script to setup and seed SQLite orders table
├── requirements.txt     # Python packages list
├── .env                 # API Credentials (ignored by Git)
└── .gitignore           # Git ignore configurations
```
