import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Desde 19.0.1.5.x (sin IR-17): crear vacias las columnas de la casilla
    IR-17 en account_move. Si Odoo las crea, calcula los dos campos en todos
    los asientos de la base; la post-migracion los calcula solo en las
    facturas de compra que aplican."""
    cr.execute("""
        SELECT column_name FROM information_schema.columns
         WHERE table_name = 'account_move'
           AND column_name IN ('ir17_box', 'ir17_taxable_amount')
    """)
    existing = {row[0] for row in cr.fetchall()}
    if 'ir17_box' not in existing:
        cr.execute("ALTER TABLE account_move ADD COLUMN ir17_box varchar")
    if 'ir17_taxable_amount' not in existing:
        cr.execute("ALTER TABLE account_move ADD COLUMN ir17_taxable_amount numeric")
    _logger.info(
        "l10n_do_dgii_reports %s: columnas IR-17 en account_move ya existian: %s",
        version, sorted(existing) or "ninguna",
    )
