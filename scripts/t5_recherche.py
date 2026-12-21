"""T5 : recherche sémantique avec filtre TP facultatif."""
import sys
from argparse import ArgumentParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.retrieve import Retriever  # noqa: E402


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("tp", nargs="?")
    args = parser.parse_args()
    for hit in Retriever().search(args.question, k=4, tp=args.tp):
        print(f"{hit.score:.2f}  {hit.tp:6s} {hit.source} § {hit.section}")


if __name__ == "__main__":
    main()
