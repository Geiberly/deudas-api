"""
sync_to_neon.py
---------------
Sincroniza customers + debt_accounts desde tu PostgreSQL local → Neon.
Ejecuta este script cada vez que quieras actualizar los datos en la nube.

Uso:
    python sync_to_neon.py            # sincroniza todo
    python sync_to_neon.py --watch    # sincroniza cada 5 minutos automáticamente
"""

import psycopg2
import psycopg2.extras
import os
import time
import argparse
from dotenv import load_dotenv
from datetime import datetime

load_dotenv(encoding='utf-8')

# ── Conexión local ─────────────────────────────────────────────────────────────
LOCAL_DSN = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     os.getenv("DB_PORT",     "5432"),
    "dbname":   os.getenv("DB_NAME",     "ventas"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# ── Conexión Neon (nube) ───────────────────────────────────────────────────────
NEON_DSN = os.getenv("NEON_DATABASE_URL")  # postgresql://user:pass@host/db?sslmode=require


def get_local():
    return psycopg2.connect(**LOCAL_DSN, cursor_factory=psycopg2.extras.RealDictCursor)

def get_neon():
    return psycopg2.connect(NEON_DSN, cursor_factory=psycopg2.extras.RealDictCursor)


def sync():
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Iniciando sincronización...")

    local = get_local()
    neon  = get_neon()
    lc = local.cursor()
    nc = neon.cursor()

    try:
        # ── 1. Traer datos locales ─────────────────────────────────────────
        lc.execute("SELECT * FROM customers")
        customers = lc.fetchall()

        lc.execute("SELECT * FROM debt_accounts")
        debt_accounts = lc.fetchall()

        print(f"  → {len(customers)} clientes | {len(debt_accounts)} cuentas de deuda")

        # ── 2. Upsert customers ────────────────────────────────────────────
        for c in customers:
            nc.execute("""
                INSERT INTO customers
                    (id, name, document_type, document_number, phone, address, email,
                     created_at, updated_at)
                VALUES
                    (%(id)s, %(name)s, %(document_type)s, %(document_number)s,
                     %(phone)s, %(address)s, %(email)s, %(created_at)s, %(updated_at)s)
                ON CONFLICT (id) DO UPDATE SET
                    name            = EXCLUDED.name,
                    document_type   = EXCLUDED.document_type,
                    document_number = EXCLUDED.document_number,
                    phone           = EXCLUDED.phone,
                    address         = EXCLUDED.address,
                    email           = EXCLUDED.email,
                    updated_at      = EXCLUDED.updated_at
            """, dict(c))

        # ── 3. Upsert debt_accounts ────────────────────────────────────────
        for d in debt_accounts:
            nc.execute("""
                INSERT INTO debt_accounts
                    (id, customer_id, balance_usd, balance_bs, status,
                     last_activity_at, last_paid_at, created_at, updated_at)
                VALUES
                    (%(id)s, %(customer_id)s, %(balance_usd)s, %(balance_bs)s,
                     %(status)s, %(last_activity_at)s, %(last_paid_at)s,
                     %(created_at)s, %(updated_at)s)
                ON CONFLICT (customer_id) DO UPDATE SET
                    balance_usd      = EXCLUDED.balance_usd,
                    balance_bs       = EXCLUDED.balance_bs,
                    status           = EXCLUDED.status,
                    last_activity_at = EXCLUDED.last_activity_at,
                    last_paid_at     = EXCLUDED.last_paid_at,
                    updated_at       = EXCLUDED.updated_at
            """, dict(d))

        neon.commit()
        print(f"  ✅ Sincronización completada.")

    except Exception as e:
        neon.rollback()
        print(f"  ❌ Error: {e}")
        raise
    finally:
        lc.close(); nc.close()
        local.close(); neon.close()


def watch(interval_minutes: int = 5):
    print(f"Modo automático: sincronizando cada {interval_minutes} minutos. Ctrl+C para detener.")
    while True:
        try:
            sync()
        except Exception:
            pass
        time.sleep(interval_minutes * 60)


if __name__ == "__main__":
    if not NEON_DSN:
        print("❌ Falta NEON_DATABASE_URL en el archivo .env")
        exit(1)

    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true",
                        help="Sincronizar automáticamente cada 5 minutos")
    parser.add_argument("--interval", type=int, default=5,
                        help="Minutos entre sincronizaciones (default: 5)")
    args = parser.parse_args()

    if args.watch:
        watch(args.interval)
    else:
        sync()