"""Comandos manuais do módulo de dados; não executa agendamentos ao iniciar."""

import argparse
import asyncio
import json
import logging
import sys
from datetime import date

import sqlalchemy as sa
from radar_data.database import create_database_engine
from radar_data.historical import HistoricalScope
from radar_data.identity import CollectionError
from radar_data.sample import SampleConfig, run_collection


def main(argv=None):
    parser = argparse.ArgumentParser(description="Coletor do Radar Legislativo")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser(
        "amostra", help="Carrega uma amostra limitada da API da Câmara."
    )
    historical = commands.add_parser(
        "historico", help="Carrega o recorte histórico de produção da Câmara."
    )
    for command in (sample, historical):
        command.add_argument("--retomar", type=int, metavar="EXECUCAO_ID")
        command.add_argument("--max-requisicoes", type=int, default=5000)
        command.add_argument("--max-segundos", type=float, default=7200)
        command.add_argument("--max-alvos", type=int, default=10000)
    historical.add_argument("--legislaturas", type=int, nargs="+")
    historical.add_argument("--tipos", type=str.upper, nargs="+")
    historical.add_argument("--inicio", type=date.fromisoformat, metavar="AAAA-MM-DD")
    historical.add_argument("--fim", type=date.fromisoformat, metavar="AAAA-MM-DD")
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    engine = None
    try:
        config = SampleConfig(
            max_requests=args.max_requisicoes, max_seconds=args.max_segundos,
            max_targets=args.max_alvos,
        )
        scope = None
        if args.command == "historico":
            options = {
                name: getattr(args, name)
                for name in ("legislaturas", "tipos", "inicio", "fim")
                if getattr(args, name) is not None
            }
            if args.retomar is not None and options:
                parser.error(
                    "A retomada usa o recorte original. Informe somente o ID e os limites operacionais."
                )
            defaults = HistoricalScope()
            scope = HistoricalScope(
                tuple(options.get("legislaturas", defaults.legislatures)),
                tuple(options.get("tipos", defaults.types)),
                args.inicio,
                args.fim,
            )
        engine = create_database_engine()
        result = asyncio.run(
            run_collection(engine, config, historical=scope, origin=args.retomar)
        )
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["status"] == "sucesso" else 1
    except (CollectionError, ValueError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print(
            "Coleta interrompida; retome pelo ID de execução registrado nos logs.",
            file=sys.stderr,
        )
        return 130
    except sa.exc.SQLAlchemyError:
        print(
            "Erro de banco: confira a conexão, a migration e os registros de coleta.",
            file=sys.stderr,
        )
        return 2
    finally:
        if engine:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
