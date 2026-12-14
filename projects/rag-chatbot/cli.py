"""Command-line interface to query or re-index the Enterprise RAG Chatbot."""

import argparse
from rag_engine import EnterpriseRAG


def main() -> None:
    parser = argparse.ArgumentParser(description="Enterprise RAG CLI")
    parser.add_argument("--ask", type=str, help="Ask a single question and exit")
    parser.add_argument("--reindex", action="store_true", help="Rebuild vector index from docs_sample/")
    args = parser.parse_args()

    rag = EnterpriseRAG()
    if args.reindex:
        _, warnings = rag.reindex()
        print(f"Re-indexed {len(rag.index.chunks)} chunks from {len(rag.list_documents())} documents.")
        for w in warnings:
            print("Warning:", w)
        if not args.ask:
            return

    if args.ask:
        res = rag.ask(args.ask)
        print(res["answer"])
        print(f"\n[mode={res['mode']} | latency={res['latency_ms']}ms]")
        return

    print("Enterprise RAG CLI (go 'exit' de thoat)")
    while True:
        q = input("\nBan hoi: ").strip()
        if q.lower() in {"exit", "quit", "q"}:
            break
        res = rag.ask(q)
        print("\nTra loi:\n" + res["answer"])
        print(f"[mode={res['mode']} | latency={res['latency_ms']}ms]")


if __name__ == "__main__":
    main()
