#!/usr/bin/env python3
"""LUNAR GLOBAL DATA ENGINE - Point d'entrée principal.

Usage:
    python run_all.py plan
    python run_all.py check-sources
    python run_all.py collect --profile sample
    python run_all.py collect --profile standard
    python run_all.py collect --profile full
    python run_all.py prepare
    python run_all.py validate
    python run_all.py package
    python run_all.py handoff
    python run_all.py report
    python run_all.py all
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Ajouter le répertoire src au path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from lunar_global.orchestrator import Orchestrator


def main():
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        description="LUNAR GLOBAL DATA ENGINE - Infrastructure de données scientifiques",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commandes disponibles")
    
    # Commande plan
    subparsers.add_parser("plan", help="Génère un plan d'exécution")
    
    # Commande check-sources
    subparsers.add_parser("check-sources", help="Vérifie l'état de toutes les sources")
    
    # Commande collect
    collect_parser = subparsers.add_parser("collect", help="Lance la collecte de données")
    collect_parser.add_argument(
        "--profile",
        choices=["catalog", "sample", "standard", "full"],
        default="sample",
        help="Profil de collecte (défaut: sample)",
    )
    collect_parser.add_argument(
        "--domains",
        nargs="+",
        help="IDs des domaines à collecter (défaut: tous)",
    )
    
    # Commande prepare
    subparsers.add_parser("prepare", help="Prépare les données collectées")
    
    # Commande validate
    subparsers.add_parser("validate", help="Valide les données")
    
    # Commande package
    subparsers.add_parser("package", help="Crée le paquet pour LUNAR OS")
    
    # Commande handoff
    subparsers.add_parser("handoff", help="Effectue la transmission à LUNAR OS")
    
    # Commande report
    subparsers.add_parser("report", help="Génère le rapport final")
    
    # Commande all
    subparsers.add_parser("all", help="Exécute toute la chaîne de traitement")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Initialiser l'orchestrateur
    try:
        orchestrator = Orchestrator()
    except Exception as e:
        print(f"Erreur lors de l'initialisation: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Exécuter la commande
    try:
        if args.command == "plan":
            result = orchestrator.plan()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "check-sources":
            result = orchestrator.check_sources()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "collect":
            result = orchestrator.collect(
                profile=args.profile,
                domain_ids=args.domains,
            )
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "prepare":
            result = orchestrator.prepare()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "validate":
            result = orchestrator.validate()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "package":
            result = orchestrator.package()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "handoff":
            result = orchestrator.handoff()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "report":
            result = orchestrator.report()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
        elif args.command == "all":
            result = orchestrator.run_all()
            print(json.dumps(result, indent=2, ensure_ascii=False))
        
    except Exception as e:
        print(f"Erreur lors de l'exécution: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
