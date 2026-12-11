import json

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from collections import defaultdict

from .ir17_constants import IR17_BOX_SELECTION, IR17_DIGITAL_KEYWORDS, IR17_REMESA_THRESHOLD


class InvoiceServiceTypeDetail(models.Model):
    _name = 'invoice.service.type.detail'
    _description = "Invoice Service Type Detail"

    name = fields.Char()
    code = fields.Char(size=2)
    parent_code = fields.Char()

    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "Code must be unique",
    )


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _get_invoice_payment_widget(self):
        """
        In Odoo 19 the invoice_payments_widget JSON field was removed.
        Reconciled payments are obtained directly from the move's payable /
        receivable lines through matched_debit_ids / matched_credit_ids.
        """
        payments = []
        if self.payment_state not in ('paid', 'in_payment'):
            return payments

        pay_term_lines = self.line_ids.filtered(
            lambda l: l.account_id.account_type in (
                'asset_receivable', 'liability_payable'
            )
        )
        for line in pay_term_lines:
            # out_invoice / in_refund: payment shows in matched_credit_ids
            for partial in line.matched_credit_ids:
                counterpart = partial.credit_move_id
                payments.append({
                    'account_payment_id': counterpart.payment_id.id
                        if counterpart.payment_id else False,
                    'move_id': counterpart.move_id.id,
                    # Prefer the actual account.payment date; fall back to the
                    # reconciled line's move date for manual reconciliations.
                    'date': counterpart.payment_id.date
                        if counterpart.payment_id else counterpart.date,
                    'amount': partial.amount,
                })
            # in_invoice / out_refund: payment shows in matched_debit_ids
            for partial in line.matched_debit_ids:
                counterpart = partial.debit_move_id
                payments.append({
                    'account_payment_id': counterpart.payment_id.id
                        if counterpart.payment_id else False,
                    'move_id': counterpart.move_id.id,
                    'date': counterpart.payment_id.date
                        if counterpart.payment_id else counterpart.date,
                    'amount': partial.amount,
                })
        return payments

    @api.depends('payment_state', 'invoice_date',
                 'line_ids.matched_credit_ids', 'line_ids.matched_debit_ids')
    def _compute_invoice_payment_date(self):
        for inv in self:
            payment_date = False

            if inv.payment_state in ('paid', 'in_payment'):
                dates = [
                    payment['date'] for payment in inv._get_invoice_payment_widget()
                ]
                if dates:
                    max_date = max(dates)
                    invoice_date = inv.invoice_date
                    payment_date = max_date if max_date >= invoice_date \
                        else invoice_date

            inv.payment_date = payment_date

    def _get_tax_line_ids(self):
        return self.line_ids.filtered(lambda l: l.tax_line_id)

    @api.depends(
        'state', 
        'line_ids', 
        'line_ids.balance', 
        'line_ids.tax_line_id',
        'l10n_do_is_subject_to_proportionality'
    )
    def _compute_taxes_fields(self):
        
        """Compute invoice common taxes fields"""
        
        for inv in self:

            inv.invoiced_itbis = 0
            inv.selective_tax = 0
            inv.other_taxes = 0
            inv.legal_tip = 0
            inv.advance_itbis = 0
            
            inv.cost_itbis = 0
            inv.proportionality_tax = 0
            
            tax_line_ids = inv._get_tax_line_ids()
            
            if inv.state != 'draft' and tax_line_ids:
                
                # Taxes
                # The ITBIS carried to cost is part of the invoiced ITBIS: the
                # 606 reports it inside column 14 and subtracts it from the
                # ITBIS to advance
                inv.invoiced_itbis = abs(sum(tax_line_ids.filtered(
                    lambda tax: tax.tax_line_id.l10n_do_tax_type in ('itbis', 'itbis_cost')).mapped('balance')
                ))
                inv.selective_tax = abs(sum(tax_line_ids.filtered(
                    lambda tax: tax.tax_line_id.l10n_do_tax_type == 'isc').mapped('balance')
                ))
                inv.other_taxes = abs(sum(
                    tax_line_ids.filtered(
                        lambda tax: tax.tax_line_id.l10n_do_tax_type == 'other').mapped('balance')
                ))
                inv.legal_tip = abs(sum(
                    tax_line_ids.filtered(
                        lambda tax: tax.tax_line_id.l10n_do_tax_type == 'tip').mapped('balance')
                ))

                # ITBIS carried to cost: taxes with DGII type "ITBIS carried to cost"
                inv.cost_itbis = abs(sum(
                    tax_line_ids.filtered(
                        lambda tax: tax.tax_line_id.l10n_do_tax_type == 'itbis_cost').mapped('balance')
                ))

                # TODO: investigate Subject to proportionality
                # The ITBIS carried to cost is not subject to proportionality
                inv.proportionality_tax = (inv.invoiced_itbis - inv.cost_itbis) \
                    if inv.l10n_do_is_subject_to_proportionality else 0
                inv.advance_itbis = inv.invoiced_itbis - inv.cost_itbis

    @api.depends(
        'state',
        'payment_state',
        'line_ids', 
        'line_ids.balance', 
        'line_ids.tax_line_id'
    )
    def _compute_withholding_taxes(self):
        # Withholdings
        for inv in self:
            tax_line_ids = inv._get_tax_line_ids()
            
            inv.withholding_itbis = abs(sum(
                tax_line_ids.filtered(
                    lambda tax: tax.tax_line_id.l10n_do_tax_type == 'ritbis').mapped('balance')
            ))

            inv.income_withholding = abs(sum(
                tax_line_ids.filtered(
                    lambda tax: tax.tax_line_id.l10n_do_tax_type in ('isr', 'rext')
                ).mapped('balance')
            ))

    @api.depends(
        'state',
        'invoice_date',
        'invoice_line_ids', 
        'invoice_line_ids.product_id',
        'invoice_line_ids.price_subtotal',
        'invoice_line_ids.balance'
    )
    def _compute_amount_fields(self):
        
        """Compute Purchase amount by product type"""
        
        for inv in self:
            service_amount = 0
            good_amount = 0
            
            if inv.state != 'draft' and inv.invoice_date:
                for line in inv.invoice_line_ids:
                    if not line.product_id:
                        service_amount += abs(line.balance)
                    
                    elif line.product_id.type in ['product', 'consu']:
                        good_amount += abs(line.balance)
                    
                    else:
                        service_amount += abs(line.balance)

            inv.service_total_amount = service_amount
            inv.good_total_amount = good_amount

    @api.depends(
        'state',
        'invoice_line_ids', 
        'invoice_line_ids.product_id', 
    )
    def _compute_isr_withholding_type(self):
        """Compute ISR Withholding Type

        Keyword / Values:
        01 -- Alquileres
        02 -- Honorarios por Servicios
        03 -- Otras Rentas
        04 -- Rentas Presuntas
        05 -- Intereses Pagados a Personas Jurídicas
        06 -- Intereses Pagados a Personas Físicas
        07 -- Retención por Proveedores del Estado
        08 -- Juegos Telefónicos
        """
        for inv in self:
            inv.isr_withholding_type = False
            
            if inv.move_type == 'in_invoice' and inv.state != 'draft':
                isr = [
                    tax_line.tax_line_id
                    for tax_line in inv._get_tax_line_ids()
                    if tax_line.tax_line_id.l10n_do_tax_type in ('isr', 'rext')
                ]
                if isr:
                    inv.isr_withholding_type = isr.pop(0).isr_retention_type

    def _get_payment_string(self):
        """Compute Vendor Bills payment method string

        Keyword / Values:
        cash        -- Efectivo code 01
        bank        -- Cheques / Transferencias / Depósitos code 02
        card        -- Tarjeta Crédito / Débito code 03
        credit      -- Compra a Crédito code 04
        swap        -- Permuta code 05
        credit_note -- Notas de Crédito code 06
        mixed       -- Mixto code 07
        """
        payment_code = "mixed"
        payments_widget = self._get_invoice_payment_widget()
        
        if len(payments_widget) > 1:
            return payment_code

        for payment in payments_widget:
            payment_id = self.env['account.payment'].browse(payment.get('account_payment_id', False))
            move_id = self.env['account.move'].browse(payment.get('move_id', False))
            
            if payment_id and payment_id.journal_id.type in ['cash', 'bank']:
                payment_code = payment_id.journal_id.l10n_do_payment_form

            # Odoo 19 credit card journals (type 'credit'): their own payment
            # form if set, otherwise Tarjeta Crédito / Débito (03).
            if payment_id and payment_id.journal_id.type == 'credit':
                payment_code = payment_id.journal_id.l10n_do_payment_form or 'card'

            # If payment is account move assume it is a credit note
            if move_id.is_invoice():
                payment_code = "credit_note"

        return payment_code

    @api.depends('payment_state',
                 'line_ids.matched_credit_ids', 'line_ids.matched_debit_ids')
    def _compute_in_invoice_payment_form(self):
        for inv in self:
            if inv.payment_state in ('paid', 'in_payment'):
                payment_dict = {
                    'cash': '01', 
                    'bank': '02', 
                    'card': '03',
                    'credit': '04', 
                    'swap': '05',
                    'credit_note': '06', 
                    'mixed': '07'
                }
                inv.payment_form = payment_dict.get(inv._get_payment_string())
            else:
                inv.payment_form = '04'

    def _l10n_do_ncf_prefix(self):
        """NCF type of the invoice (B01, E31, B17...) from l10n_do_accounting.

        Only B (paper) and E (electronic) document types have a fiscal prefix;
        'Sin NCF' (NF) and 'Importacion' (N) return False.
        """
        self.ensure_one()
        doc_type = self.l10n_latam_document_type_id
        if doc_type and doc_type.code in ('B', 'E'):
            return doc_type.doc_code_prefix or False
        return False

    @api.depends('l10n_latam_document_type_id', 'l10n_latam_document_type_id.doc_code_prefix')
    def _compute_is_exterior(self):
        for inv in self:
            inv.is_exterior = bool(inv.l10n_latam_document_type_id) and \
                inv._l10n_do_ncf_prefix() in ('B17', 'E47', False)

    @api.onchange('service_type')
    def onchange_service_type(self):
        self.service_type_detail = False
        return {
            'domain': {
                'service_type_detail': [
                    ('parent_code', '=', self.service_type)
                    ]
            }
        }

    @api.onchange('journal_id')
    def ext_onchange_journal_id(self):
        self.service_type = False
        self.service_type_detail = False

    # TODO: 
    # ISR Percibido       --> Este campo se va con 12 espacios en 0 para el 606
    # ITBIS Percibido     --> Este campo se va con 12 espacios en 0 para el 606
    service_total_amount = fields.Monetary(
        string="Service Total Amount",
        compute='_compute_amount_fields',
        currency_field='company_currency_id',
        store=True
    )
    good_total_amount = fields.Monetary(
        string="Good Total Amount",
        compute='_compute_amount_fields',
        currency_field='company_currency_id',
        store=True
    )
    invoiced_itbis = fields.Monetary(
        string="Invoiced ITBIS",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    )
    proportionality_tax = fields.Monetary(
        string="Proportionality Tax",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    )
    cost_itbis = fields.Monetary(
        string="Cost Itbis",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    )
    advance_itbis = fields.Monetary(
        string="Advanced ITBIS",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    )
    isr_withholding_type = fields.Char(
        string="ISR Withholding Type",
        compute='_compute_isr_withholding_type',
        size=2,
        store=True
    )
    selective_tax = fields.Monetary(
        string="Selective Tax",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    )
    other_taxes = fields.Monetary(
        string="Other taxes",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    )
    legal_tip = fields.Monetary(
        string="Legal tip amount",
        compute='_compute_taxes_fields',
        currency_field='company_currency_id',
        store=True
    ) 
    withholding_itbis = fields.Monetary(
        string="Withholding ITBIS",
        compute='_compute_withholding_taxes',
        currency_field='company_currency_id',
        store=True
    )
    income_withholding = fields.Monetary(
        string="Income Withholding",
        compute='_compute_withholding_taxes',
        currency_field='company_currency_id',
        store=True
    )
    payment_date = fields.Date(
        string="Payment date",
        compute='_compute_invoice_payment_date', 
        store=True,
    )
    payment_form = fields.Selection(
        string="Payment form",
        selection=[
            ('01', 'Cash'),
            ('02', 'Check / Transfer / Deposit'),
            ('03', 'Credit Card / Debit Card'),
            ('04', 'Credit'), 
            ('05', 'Swap'),
            ('06', 'Credit Note'), 
            ('07', 'Mixed')
        ],
        compute='_compute_in_invoice_payment_form',
    )
    is_exterior = fields.Boolean(
        compute='_compute_is_exterior', 
    )
    service_type = fields.Selection(
        string='Service type',
        selection=[
            ('01', 'Personnel Expenses'),
            ('02', 'Expenses for Work, Supplies and Services'),
            ('03', 'Rentals'),
            ('04', 'Fixed Asset Expenses'),
            ('05', 'Representation Expenses'),
            ('06', 'Financial Expenses'),
            ('07', 'Insurance Expenses'),
            ('08', 'Royalties and Other Intangibles Expenses')
        ]
    )
    service_type_detail = fields.Many2one(
        string='Service type detail',
        comodel_name='invoice.service.type.detail',
    )
    fiscal_status = fields.Selection(
        selection=[
            ('normal', 'Partial'), 
            ('blocked', 'Not Sent'),
            ('done', 'Reported'), 
        ],
        copy=False,
        help="* The \'Green\' status means the invoice was sent to the DGII.\n"
        "* The \'Red\' status means the invoice is in a DGII report but has not yet been sent to the DGII.\n"
        "* The \'Grey\' status means Has not yet been reported or was partially reported.",
        default='normal'
    )
    l10n_do_is_subject_to_proportionality = fields.Boolean( 
        string='Subject to proportionality',
        help='Indicates if the invoice is subject to proportionality tax.',
        # default=lambda self: self._default_l10n_do_is_subject_to_proportionality()
    )
    ir17_box = fields.Selection(
        selection=IR17_BOX_SELECTION,
        string='IR-17 Box',
        compute='_compute_ir17_box',
        store=True,
        readonly=False,
        help='Casilla IR-17 2026. Se calcula desde el impuesto ISR, el NCF y el tipo de servicio.',
    )
    ir17_taxable_amount = fields.Monetary(
        string='IR-17 Taxable Amount',
        compute='_compute_ir17_taxable_amount',
        currency_field='company_currency_id',
        store=True,
    )

    @api.onchange('move_type')
    def _default_l10n_do_is_subject_to_proportionality(self):
        """Determines the default value for the field based on the company and move type."""
        for record in self:
            if record.company_id.l10n_do_is_subject_to_proportionality and record.move_type in ('in_invoice', 'out_invoice'):
                record.l10n_do_is_subject_to_proportionality = True

    @api.constrains('l10n_do_is_subject_to_proportionality')
    def l10n_do_is_subject_to_proportionality_constrains(self):
        for inv in self:
            if inv.fiscal_status == 'done':
                raise ValidationError(
                    _('You cannot change the proportionality status of a reported invoice.'))

    @api.model
    def norma_recompute(self):
        """
        Force the recomputation of the module's stored computed fields for the
        selected invoices. Useful to refresh invoices that already existed
        before installing/upgrading this module, or when the DGII
        configuration changes.
        """
        active_ids = self.env.context.get("active_ids") or self.ids
        invoice_ids = self.browse(active_ids)
        field_names = [
            'service_total_amount', 'good_total_amount', 'invoiced_itbis',
            'proportionality_tax', 'cost_itbis', 'advance_itbis',
            'isr_withholding_type', 'selective_tax', 'other_taxes', 'legal_tip',
            'withholding_itbis', 'income_withholding', 'payment_date',
            'ir17_taxable_amount',
        ]
        # Only mark fields that are actually stored AND computed; Odoo 19 raises
        # if you try to recompute a non-stored or non-computed field.
        computed_fields = [
            self._fields[name] for name in field_names
            if name in self._fields
            and self._fields[name].store and self._fields[name].compute
        ]
        for field in computed_fields:
            self.env.add_to_compute(field, invoice_ids)

        # La casilla IR-17 se puede corregir a mano: solo se calcula si esta vacia.
        without_box = invoice_ids.filtered(lambda inv: not inv.ir17_box)
        if without_box:
            self.env.add_to_compute(self._fields['ir17_box'], without_box)

        if invoice_ids:
            invoice_ids.flush_recordset([f.name for f in computed_fields] + ['ir17_box'])
        return True

    def _is_ir17_exterior_ncf(self):
        self.ensure_one()
        return self._l10n_do_ncf_prefix() in ('B17', 'E47') or self.is_exterior

    def _get_isr_tax_lines(self):
        self.ensure_one()
        return self._get_tax_line_ids().filtered(
            lambda line: line.tax_line_id.l10n_do_tax_type in ('isr', 'rext')
            or line.tax_line_id.ir17_box
            or (line.tax_line_id.isr_retention_type and line.tax_line_id.amount < 0)
        )

    @api.depends(
        'state',
        'l10n_latam_document_type_id',
        'l10n_latam_document_type_id.doc_code_prefix',
        'isr_withholding_type',
        'service_type',
        'partner_id',
        'partner_id.name',
        'amount_untaxed_signed',
        'line_ids.tax_line_id',
        'line_ids.tax_line_id.ir17_box',
        'line_ids.tax_line_id.l10n_do_tax_type',
        'line_ids.tax_line_id.isr_retention_type',
    )
    def _compute_ir17_box(self):
        for inv in self:
            if inv.move_type not in ('in_invoice', 'in_refund'):
                inv.ir17_box = False
                continue
            inv.ir17_box = inv._suggest_ir17_box() or False

    def _suggest_ir17_box(self):
        self.ensure_one()
        isr_lines = self._get_isr_tax_lines()
        if isr_lines:
            return str(isr_lines[0].tax_line_id.get_ir17_box())

        if self.isr_withholding_type:
            Tax = self.env['account.tax']
            return str(Tax._ir17_box_from_isr_type(self.isr_withholding_type))

        if self._is_ir17_exterior_ncf():
            if self.service_type == '08':
                return '22'
            partner_name = (self.partner_id.name or '').lower()
            if any(keyword in partner_name for keyword in IR17_DIGITAL_KEYWORDS):
                return '23'
            if abs(self.amount_untaxed_signed) > IR17_REMESA_THRESHOLD:
                return '24'
            return '10'

        return False

    @api.depends(
        'state',
        'line_ids.balance',
        'line_ids.tax_line_id',
        'line_ids.tax_base_amount',
        'amount_untaxed_signed',
        'income_withholding',
    )
    def _compute_ir17_taxable_amount(self):
        for inv in self:
            taxable = 0.0
            if inv.move_type not in ('in_invoice', 'in_refund'):
                inv.ir17_taxable_amount = taxable
                continue
            isr_lines = inv._get_isr_tax_lines()
            if isr_lines:
                taxable = abs(sum(isr_lines.mapped('tax_base_amount')))
            elif inv.income_withholding or inv._is_ir17_exterior_ncf():
                taxable = abs(inv.amount_untaxed_signed)
            inv.ir17_taxable_amount = taxable


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    @api.constrains('tax_line_id', 'tax_ids')
    def _check_isr_tax(self):
        """Restrict one ISR tax per invoice"""

        for line in self:
            if line.tax_line_id and \
                line.move_id.is_invoice() and \
                line.move_id.l10n_latam_use_documents:

                isr_taxes = [
                    tax_line.tax_line_id.isr_retention_type 
                    for tax_line in line.move_id._get_tax_line_ids()
                    if tax_line.tax_line_id.l10n_do_tax_type == 'isr'
                ]
                
                if len(set(isr_taxes)) > 1:
                    raise ValidationError(_('An invoice cannot have multiple withholding taxes.'))
                
