import os
import json
import sqlite3
from typing import TypedDict, List, Literal
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from langgraph.graph import StateGraph, END

# Initialize core variables and configurations
load_dotenv()
llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)

# Connect to our real open-source vector store data layer
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vector_db = Chroma(persist_directory="./agent_chroma_db", embedding_function=embeddings)

# --- 1. STATE INTERFACE SPECIFICATION ---
class AgentState(TypedDict):
    query: str
    routing_destination: str
    retrieved_data: str
    critic_evaluation: str
    final_response: str
    citations: List[str]

# --- 2. STRUCTURED ROUTER SCHEMA ---
class RouteIntent(BaseModel):
    destination: Literal["KNOWLEDGE_BASE", "ACCOUNT_DATABASE", "OUT_OF_BOUNDS"] = Field(
        description="Select KNOWLEDGE_BASE for rules on refunds, timelines, or broken box seals. "
                    "Select ACCOUNT_DATABASE for actions tracking a specific order ID like ORD-XXXXX. "
                    "Select OUT_OF_BOUNDS for unrelated requests like code or recipes."
    )

# --- 3. PROMPT PIPELINE CHAINS ---
router_chain = ChatPromptTemplate.from_messages([
    ("system", "You are an expert intent routing classifier. Categorize the user's inquiry query accurately into the structured classification schema."),
    ("human", "{query}")
]) | llm.with_structured_output(RouteIntent)

critic_chain = ChatPromptTemplate.from_messages([
    ("system", "You are an audit validation critic. Check if the text context contains explicit data to fully answer the user query.\n"
               "Respond with exactly one word: 'YES' or 'NO'."),
    ("human", "Context:\n{context}\n\nQuestion: {question}")
]) | llm | StrOutputParser()

generator_chain = ChatPromptTemplate.from_messages([
    ("system", "You are an enterprise e-commerce customer support assistant. Answer the user question comprehensively using ONLY the provided facts context.\n"
               "Format your findings into clear Markdown lists. If data doesn't match, state you cannot find it inside internal docs."),
    ("human", "Context:\n{context}\n\nQuestion: {question}")
]) | llm | StrOutputParser()

# --- 4. THE COMPUTATIONAL NODES ---
def route_intent_node(state: AgentState):
    decision = router_chain.invoke({"query": state["query"]})
    return {"routing_destination": decision.destination}

def retrieve_knowledge_node(state: AgentState):
    hits = vector_db.similarity_search_with_score(state["query"], k=1)
    if not hits or hits[0][1] > 1.2:
        return {"retrieved_data": "", "citations": []}
    doc, score = hits[0]
    return {
        "retrieved_data": doc.page_content,
        "citations": [f"Knowledge Base Vector -> Manual: {doc.metadata.get('source')}, Ch: {doc.metadata.get('chapter')}"]
    }

def query_account_database_node(state: AgentState):
    extracted_id = llm.invoke(f"Extract only the raw Order ID (e.g. ORD-77166) from this text: '{state['query']}'. If none exists, write 'NONE'.").content.strip()
    
    if "NONE" in extracted_id:
        return {"retrieved_data": "", "citations": []}
        
    connection = sqlite3.connect("ecommerce.db")
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM customer_orders WHERE order_id = ?", (extracted_id,))
    row = cursor.fetchone()
    connection.close()
    
    if not row:
        return {"retrieved_data": f"No active ledger matching Order ID {extracted_id}", "citations": []}
        
    payload = f"Database Order Row: ID={row[0]}, Name={row[1]}, Item={row[2]}, Date={row[3]}, Status={row[4]}, Tracking={row[5]}, Paid=INR {row[6]}"
    return {"retrieved_data": payload, "citations": [f"Relational Server -> Table: customer_orders, Primary Key: {extracted_id}"]}

def evaluate_context_critic_node(state: AgentState):
    if not state["retrieved_data"] or "No active ledger" in state["retrieved_data"]:
        return {"critic_evaluation": "NO"}
    vote = critic_chain.invoke({"context": state["retrieved_data"], "question": state["query"]}).strip().upper()
    return {"critic_evaluation": vote}

def execute_generation_node(state: AgentState):
    reply = generator_chain.invoke({"context": state["retrieved_data"], "question": state["query"]})
    return {"final_response": reply}

def trigger_fallback_node(state: AgentState):
    fallback = "I apologize, but I am unable to locate verified policy records or transactional details matching your query. Would you like me to open a ticket with a live specialist team?"
    return {"final_response": fallback, "citations": []}

# --- 5. GRAPH CONDITIONAL ROUTING EDGES ---
def first_routing_edge(state: AgentState):
    dest = state["routing_destination"]
    return "kb_node" if dest == "KNOWLEDGE_BASE" else ("db_node" if dest == "ACCOUNT_DATABASE" else "fallback_node")

def critic_routing_edge(state: AgentState):
    return "gen_node" if "YES" in state["critic_evaluation"] else "fallback_node"

# --- 6. WORKFLOW COMPILATION ENGINE ---
workflow = StateGraph(AgentState)
workflow.add_node("intent_classifier", route_intent_node)
workflow.add_node("kb_node", retrieve_knowledge_node)
workflow.add_node("db_node", query_account_database_node)
workflow.add_node("critic_evaluator", evaluate_context_critic_node)
workflow.add_node("gen_node", execute_generation_node)
workflow.add_node("fallback_node", trigger_fallback_node)

workflow.set_entry_point("intent_classifier")
workflow.add_conditional_edges("intent_classifier", first_routing_edge, {"kb_node": "kb_node", "db_node": "db_node", "fallback_node": "fallback_node"})
workflow.add_edge("kb_node", "critic_evaluator")
workflow.add_edge("db_node", "critic_evaluator")
workflow.add_conditional_edges("critic_evaluator", critic_routing_edge, {"gen_node": "gen_node", "fallback_node": "fallback_node"})
workflow.add_edge("gen_node", END)
workflow.add_edge("fallback_node", END)

agent_app = workflow.compile()

# --- 7. AUTOMATED VERIFICATION SUITE ---
if __name__ == "__main__":
    print("\n=== SYSTEM RUNNING MULTI-SOURCE EXECUTION TARGETS ===\n")
    
    # Test A: SQL Relational Lane Target
    q1 = "Can you look into our database logs and fetch the processing status of my order ORD-77166?"
    res1 = agent_app.invoke({"query": q1})
    print(f"User: {q1}\nAgent: {res1['final_response']}\nSources: {res1['citations']}\n")
    print("-" * 50 + "\n")
    
    # Test B: Unstructured Local Vectors Target
    q2 = "What happens if I try to request an account exchange value but the retail box seal is broken?"
    res2 = agent_app.invoke({"query": q2})
    print(f"User: {q2}\nAgent: {res2['final_response']}\nSources: {res2['citations']}\n")
    print("-" * 50 + "\n")
    
    # Test C: Off-topic Fallback Target
    q3 = "Can you give me a step by step recipe to bake a chocolate lava cake?"
    res3 = agent_app.invoke({"query": q3})
    print(f"User: {q3}\nAgent: {res3['final_response']}\nSources: {res3['citations']}\n")