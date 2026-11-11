"""Comandos manuais do módulo de dados; não executa agendamentos ao iniciar."""

import argparse
import asyncio
import json
import logging
import sys

import sqlalchemy as sa
from radar_data.database import create_database_engine
from radar_data.identity import CollectionError
from radar_data.sample import SampleConfig, run_sample


def main(argv=None):
    parser = argparse.ArgumentParser(description="Coletor do Radar Legislativo")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser(
        "amostra", help="Carrega uma amostra limitada da API da Câmara."
    )
    sample.add_argument("--retomar", type=int, metavar="EXECUCAO_ID")
    sample.add_argument("--max-requisicoes", type=int, default=5000)
    sample.add_argument("--max-segundos", type=float, default=7200)
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    engine = None
    try:
        config = SampleConfig(
            max_requests=args.max_requisicoes, max_seconds=args.max_segundos
        )
        engine = create_database_engine()
        result = asyncio.run(run_sample(engine, config, origin=args.retomar))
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
