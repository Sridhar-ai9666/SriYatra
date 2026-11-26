"""add_expense_bank_details_and_telemetry_fields

Revision ID: ab2f9fad5f40
Revises: c7d8e9f0a1b2
Create Date: 2026-11-26 19:40:48.164322
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision: str = 'ab2f9fad5f40'
down_revision: Union[str, None] = 'c7d8e9f0a1b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tables = set(insp.get_table_names())

    def ensure_columns(table: str, cols_spec: list[tuple[str, sa.Column]]) -> None:
        if table not in tables:
            return
        existing = {c['name'] for c in insp.get_columns(table)}
        for col_name, col in cols_spec:
            if col_name not in existing:
                op.add_column(table, col)

    ensure_columns('cab_telemetries', [
        ('start_photo_source', sa.Column('start_photo_source', sa.String(length=30), nullable=True)),
        ('end_photo_source', sa.Column('end_photo_source', sa.String(length=30), nullable=True)),
    ])
    ensure_columns('expense_claims', [
        ('employee_payment_mode', sa.Column('employee_payment_mode', sa.String(length=20), nullable=True)),
        ('expense_type', sa.Column('expense_type', sa.String(length=50), nullable=True)),
        ('expense_type_other', sa.Column('expense_type_other', sa.String(length=200), nullable=True)),
        ('remarks', sa.Column('remarks', sa.Text(), nullable=True)),
        ('upi_id', sa.Column('upi_id', sa.String(length=100), nullable=True)),
        ('bank_name', sa.Column('bank_name', sa.String(length=120), nullable=True)),
        ('bank_account_number', sa.Column('bank_account_number', sa.String(length=60), nullable=True)),
        ('account_holder_name', sa.Column('account_holder_name', sa.String(length=160), nullable=True)),
        ('ifsc_code', sa.Column('ifsc_code', sa.String(length=30), nullable=True)),
        ('attachment_url', sa.Column('attachment_url', sa.String(length=500), nullable=True)),
    ])
    if 'expense_items' in tables:
        vcol = next((c for c in insp.get_columns('expense_items') if c['name'] == 'vendor_merchant_name'), None)
        if vcol is not None and not vcol.get('nullable', True):
            op.alter_column(
                'expense_items',
                'vendor_merchant_name',
                existing_type=mysql.VARCHAR(collation='utf8mb4_unicode_ci', length=160),
                nullable=True,
            )
    ensure_columns('hotel_stay_verifications', [
        ('check_in_photo_url', sa.Column('check_in_photo_url', sa.String(length=500), nullable=True)),
        ('check_in_photo_source', sa.Column('check_in_photo_source', sa.String(length=30), nullable=True)),
        ('check_in_remarks', sa.Column('check_in_remarks', sa.String(length=500), nullable=True)),
        ('check_out_photo_source', sa.Column('check_out_photo_source', sa.String(length=30), nullable=True)),
        ('check_out_remarks', sa.Column('check_out_remarks', sa.String(length=500), nullable=True)),
    ])
    ensure_columns('users', [
        ('upi_id', sa.Column('upi_id', sa.String(length=100), nullable=True)),
        ('bank_name', sa.Column('bank_name', sa.String(length=120), nullable=True)),
        ('bank_account_number', sa.Column('bank_account_number', sa.String(length=60), nullable=True)),
        ('account_holder_name', sa.Column('account_holder_name', sa.String(length=160), nullable=True)),
        ('ifsc_code', sa.Column('ifsc_code', sa.String(length=30), nullable=True)),
    ])


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tables = set(insp.get_table_names())

    def drop_if_exists(table: str, col_names: list[str]) -> None:
        if table not in tables:
            return
        existing = {c['name'] for c in insp.get_columns(table)}
        for col_name in col_names:
            if col_name in existing:
                op.drop_column(table, col_name)

    drop_if_exists('users', ['ifsc_code', 'account_holder_name', 'bank_account_number', 'bank_name', 'upi_id'])
    drop_if_exists('hotel_stay_verifications', [
        'check_out_remarks', 'check_out_photo_source', 'check_in_remarks', 'check_in_photo_source', 'check_in_photo_url',
    ])
    if 'expense_items' in tables:
        vcol = next((c for c in insp.get_columns('expense_items') if c['name'] == 'vendor_merchant_name'), None)
        if vcol is not None and vcol.get('nullable', True):
            op.alter_column(
                'expense_items',
                'vendor_merchant_name',
                existing_type=mysql.VARCHAR(collation='utf8mb4_unicode_ci', length=160),
                nullable=False,
            )
    drop_if_exists('expense_claims', [
        'attachment_url', 'ifsc_code', 'account_holder_name', 'bank_account_number',
        'bank_name', 'upi_id', 'remarks', 'expense_type_other', 'expense_type', 'employee_payment_mode',
    ])
    drop_if_exists('cab_telemetries', ['end_photo_source', 'start_photo_source'])
