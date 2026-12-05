# IR-17 2026 — Otras retenciones y retribuciones complementarias

from collections import defaultdict

from odoo import models, fields, api, _

from .ir17_constants import (
    IR17_BOXES,
    IR9_BOXES,
    R9C_SPAIN_BOXES,
    R9C_CANADA_BOXES,
    PAYMENT_FORM_IR6,
    ir17_rate,
)


class DgiiReport(models.Model):
    _inherit = 'dgii.reports'

    ir17_declaration_type = fields.Selection(
        selection=[
            ('normal', 'Normal'),
            ('rectificative', 'Rectificativa'),
            ('informative', 'Informativa'),
        ],
        string='IR-17 Declaration Type',
        default='normal',
    )
    ir17_line_ids = fields.One2many(
        comodel_name='dgii.reports.ir17.line',
        inverse_name='dgii_report_id',
        string='IR-17 Lines',
    )
    ir6_line_ids = fields.One2many(
        comodel_name='dgii.reports.ir6.line',
        inverse_name='dgii_report_id',
        string='IR-6 Lines',
    )
    ir9_line_ids = fields.One2many(
        comodel_name='dgii.reports.ir9.line',
        inverse_name='dgii_report_id',
        string='IR-9 Lines',
    )
    r9c_line_ids = fields.One2many(
        comodel_name='dgii.reports.r9c.line',
        inverse_name='dgii_report_id',
        string='R9C Lines',
    )

    ir17_other_taxable = fields.Monetary(
        string='IR-17 Taxable (1-24)',
        compute='_compute_ir17_totals',
    )
    ir17_other_tax = fields.Monetary(
        string='IR-17 Other Withholdings (25)',
        compute='_compute_ir17_totals',
    )
    ir17_treaty_tax = fields.Monetary(
        string='IR-17 Treaties (26)',
        compute='_compute_ir17_totals',
    )
    ir17_total_other = fields.Monetary(
        string='IR-17 Total Other (27)',
        compute='_compute_ir17_totals',
    )
    ir17_complementary_base = fields.Monetary(
        string='Complementary Base (28)',
        compute='_compute_ir17_totals',
    )
    ir17_complementary_tax = fields.Monetary(
        string='Complementary Tax (28)',
        compute='_compute_ir17_totals',
    )
    ir17_tax_to_pay = fields.Monetary(
        string='Tax to Pay (29)',
        compute='_compute_ir17_totals',
    )
    ir17_difference = fields.Monetary(
        string='Difference to Pay (33)',
        compute='_compute_ir17_totals',
    )
    ir17_new_credit = fields.Monetary(
        string='New Credit (34)',
        compute='_compute_ir17_totals',
    )
    ir17_total_to_pay = fields.Monetary(
        string='Total to Pay (37)',
        compute='_compute_ir17_totals',
    )
    ir17_records = fields.Integer(
        string='IR-6 Records',
        compute='_compute_ir17_totals',
    )
    ir17_theoretical_tax = fields.Monetary(
        string='IR-17 Theoretical Tax',
        compute='_compute_ir17_totals',
        help='Impuesto según tasa oficial 2026. No se declara: es control de lo que debió retenerse.',
    )
    ir17_has_compliance_gap = fields.Boolean(
        compute='_compute_ir17_totals',
    )

    ir17_compensable = fields.Monetary(
        string='Saldos compensables (30)',
        copy=False,
    )
    ir17_payments_on_account = fields.Monetary(
        string='Pagos computables a cuenta (31)',
        copy=False,
    )
    ir17_previous_credit = fields.Monetary(
        string='Saldo a favor anterior (32)',
        copy=False,
    )
    ir17_surcharges = fields.Monetary(
        string='Recargos (35)',
        copy=False,
    )
    ir17_interest = fields.Monetary(
        string='Interés indemnizatorio (36)',
        copy=False,
    )

    ir9_vehicle = fields.Monetary(string='IR-9 Vehículos', copy=False)
    ir9_housing = fields.Monetary(string='IR-9 Viviendas', copy=False)
    ir9_domestic = fields.Monetary(string='IR-9 Personal doméstico', copy=False)
    ir9_special_discount = fields.Monetary(string='IR-9 Descuentos especiales', copy=False)
    ir9_education = fields.Monetary(string='IR-9 Asistencia educacional', copy=False)
    ir9_life_insurance = fields.Monetary(string='IR-9 Prima de seguros de vida', copy=False)
    ir9_personal_expense = fields.Monetary(string='IR-9 Gastos personales', copy=False)
    ir9_social_security = fields.Monetary(string='IR-9 Planes de seguridad social', copy=False)
    ir9_vacation = fields.Monetary(string='IR-9 Vacaciones', copy=False)
    ir9_affiliation = fields.Monetary(string='IR-9 Afiliaciones entidades', copy=False)
    ir9_other = fields.Monetary(string='IR-9 Otros', copy=False)

    # IR-9A (vehículos) e IR-9B (viviendas) son anexos internos.
    # Se muestran aquí para revisión, no para envío independiente a DGII.
    ir9a_vehicle_tax = fields.Monetary(
        string='IR-9A Impuesto (27%)',
        compute='_compute_ir9a_b_tax',
    )
    ir9b_housing_tax = fields.Monetary(
        string='IR-9B Impuesto (27%)',
        compute='_compute_ir9a_b_tax',
    )

    @api.depends('ir9_vehicle', 'ir9_housing')
    def _compute_ir9a_b_tax(self):
        for rec in self:
            rec.ir9a_vehicle_tax = (rec.ir9_vehicle or 0.0) * 0.27
            rec.ir9b_housing_tax = (rec.ir9_housing or 0.0) * 0.27

    @api.depends(
        'ir17_line_ids.tax_amount',
        'ir17_line_ids.taxable_amount',
        'ir17_line_ids.box',
        'ir6_line_ids',
        'ir6_line_ids.computed_tax',
        'ir6_line_ids.withheld_amount',
    )
    def _compute_ir17_totals(self):
        for rec in self:
            other_lines = rec.ir17_line_ids.filtered(lambda line: line.box and line.box <= 24)
            box_25 = rec.ir17_line_ids.filtered(lambda line: line.box == 25)
            box_26 = rec.ir17_line_ids.filtered(lambda line: line.box == 26)
            box_27 = rec.ir17_line_ids.filtered(lambda line: line.box == 27)
            box_28 = rec.ir17_line_ids.filtered(lambda line: line.box == 28)
            box_29 = rec.ir17_line_ids.filtered(lambda line: line.box == 29)
            box_33 = rec.ir17_line_ids.filtered(lambda line: line.box == 33)
            box_34 = rec.ir17_line_ids.filtered(lambda line: line.box == 34)
            box_37 = rec.ir17_line_ids.filtered(lambda line: line.box == 37)
            rec.ir17_other_taxable = sum(other_lines.mapped('taxable_amount'))
            rec.ir17_other_tax = box_25.tax_amount if box_25 else 0.0
            rec.ir17_treaty_tax = box_26.tax_amount if box_26 else 0.0
            rec.ir17_total_other = box_27.tax_amount if box_27 else 0.0
            rec.ir17_complementary_base = box_28.taxable_amount if box_28 else 0.0
            rec.ir17_complementary_tax = box_28.tax_amount if box_28 else 0.0
            rec.ir17_tax_to_pay = box_29.tax_amount if box_29 else 0.0
            rec.ir17_difference = box_33.tax_amount if box_33 else 0.0
            rec.ir17_new_credit = box_34.tax_amount if box_34 else 0.0
            rec.ir17_total_to_pay = box_37.tax_amount if box_37 else 0.0
            rec.ir17_records = len(rec.ir6_line_ids)
            rec.ir17_theoretical_tax = sum(rec.ir6_line_ids.mapped('computed_tax'))
            rec.ir17_has_compliance_gap = any(
                abs((line.computed_tax or 0.0) - (line.withheld_amount or 0.0)) > 0.01
                for line in rec.ir6_line_ids
            )

    def write(self, vals):
        res = super().write(vals)
        refresh_keys = {
            'ir9_vehicle', 'ir9_housing', 'ir9_domestic', 'ir9_special_discount',
            'ir9_education', 'ir9_life_insurance', 'ir9_personal_expense',
            'ir9_social_security', 'ir9_vacation', 'ir9_affiliation', 'ir9_other',
            'ir17_compensable', 'ir17_payments_on_account', 'ir17_previous_credit',
            'ir17_surcharges', 'ir17_interest',
        }
        if self.env.context.get('skip_ir17_refresh'):
            return res
        if refresh_keys & set(vals):
            for rec in self:
                if rec.ir17_line_ids:
                    rec._ensure_ir9_lines()
                    rec._ensure_r9c_lines()
                    rec._compute_ir17_lines()
        return res

    def _generate_report(self):
        super()._generate_report()
        self._compute_ir17_data()

    def _ensure_isr_tax_configuration(self):
        """Completa la casilla IR-17 de las facturas de compra del periodo.

        No reconfigura los impuestos de la compania (eso lo hace la instalacion)
        ni recalcula montos del 606 en facturas de otros periodos: solo calcula
        la casilla vacia (la casilla se puede corregir a mano) y el monto
        imponible IR-17 de las facturas del periodo.
        """
        invoices = self._get_invoices(['posted'], ['in_invoice', 'in_refund'])
        if not invoices:
            return
        Move = self.env['account.move']
        without_box = invoices.filtered(lambda inv: not inv.ir17_box)
        if without_box:
            self.env.add_to_compute(Move._fields['ir17_box'], without_box)
        self.env.add_to_compute(Move._fields['ir17_taxable_amount'], invoices)
        invoices.flush_recordset(['ir17_box', 'ir17_taxable_amount'])

    def _get_ir17_invoices(self):
        invoices = self._get_invoices(['posted'], ['in_invoice', 'in_refund'])
        return invoices.filtered(lambda inv: inv._is_ir17_source())

    def _compute_ir17_data(self):
        for rec in self:
            rec._ensure_isr_tax_configuration()
            rec._compute_ir6_data()
            rec._ensure_ir9_lines()
            rec._ensure_r9c_lines()
            if not rec.ir17_previous_credit:
                previous_credit = rec._previous_ir17_credit()
                if previous_credit:
                    rec.with_context(skip_ir17_refresh=True).ir17_previous_credit = previous_credit
            rec._compute_ir17_lines()

    def _compute_ir6_data(self):
        self.ensure_one()
        Ir6 = self.env['dgii.reports.ir6.line']
        Ir6.search([('dgii_report_id', '=', self.id)]).unlink()

        invoices = self._get_ir17_invoices()
        vals_list = []
        line_no = 0
        for inv in invoices:
            source = inv._get_ir17_source_values()
            if not source:
                continue
            line_no += 1
            sign = -1 if inv.move_type == 'in_refund' else 1
            partner = inv.partner_id
            rnc = False
            formatted = self.formatted_rnc_cedula(partner.vat)
            if formatted:
                rnc = formatted[0]
            ref_date = inv.payment_date if self.is_applicable_for_withholding(inv) and inv.payment_date else inv.invoice_date
            invoice_day = ref_date.day if ref_date else 0
            invoice_month = ref_date.month if ref_date else 0
            withheld = sign * source['withheld']
            computed = sign * source['computed']
            vals_list.append({
                'dgii_report_id': self.id,
                'line': line_no,
                'invoice_date': ref_date or inv.invoice_date,
                'invoice_month': invoice_month,
                'invoice_day': invoice_day,
                'payment_form': inv.payment_form,
                'payment_form_label': PAYMENT_FORM_IR6.get(inv.payment_form or '04', ''),
                'partner_id': partner.id,
                'partner_name': partner.name,
                'rnc_cedula': rnc or partner.vat,
                'partner_address': self._ir17_partner_address(partner),
                'concept_code': source['box'],
                'concept_name': IR17_BOXES[source['box']]['name'],
                'payment_amount': sign * abs(inv.amount_untaxed_signed),
                'taxable_amount': sign * source['taxable'],
                'rate': source['rate'],
                'withheld_amount': withheld,
                'computed_tax': computed,
                'pending_withholding': abs(computed) > 0.01 and abs(withheld) <= 0.01,
                'invoice_id': inv.id,
                'credit_note': inv.move_type == 'in_refund',
            })
        if vals_list:
            Ir6.create(vals_list)

    def _ir17_partner_address(self, partner):
        parts = [partner.street, partner.street2, partner.city]
        if partner.state_id:
            parts.append(partner.state_id.name)
        if partner.country_id:
            parts.append(partner.country_id.name)
        return ', '.join(part for part in parts if part)

    def _ir9_amount_map(self):
        return {
            1: self.ir9_vehicle,
            2: self.ir9_housing,
            3: self.ir9_domestic,
            4: self.ir9_special_discount,
            5: self.ir9_education,
            6: self.ir9_life_insurance,
            7: self.ir9_personal_expense,
            8: self.ir9_social_security,
            9: self.ir9_vacation,
            10: self.ir9_affiliation,
            11: self.ir9_other,
        }

    def _ensure_ir9_lines(self):
        self.ensure_one()
        Ir9 = self.env['dgii.reports.ir9.line']
        Ir9.search([('dgii_report_id', '=', self.id)]).unlink()
        amounts = self._ir9_amount_map()
        vals_list = []
        for box, name in IR9_BOXES.items():
            vals_list.append({
                'dgii_report_id': self.id,
                'box': box,
                'name': name,
                'amount': amounts.get(box, 0.0),
            })
        total = sum(amounts.values())
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 12,
            'name': _('TOTAL RETRIBUCIONES DEL MES (Casillas 1 a 11)'),
            'amount': total,
            'is_total': True,
        })
        Ir9.create(vals_list)
        return total

    def _ensure_r9c_lines(self):
        self.ensure_one()
        existing = {line.box: line for line in self.r9c_line_ids if line.box}
        R9c = self.env['dgii.reports.r9c.line']
        to_create = []

        def add_box(box, name, country, display_type=False):
            if box in existing:
                existing[box].name = name
                return
            to_create.append({
                'dgii_report_id': self.id,
                'box': box,
                'name': name,
                'country': country,
                'display_type': display_type,
            })

        if not any(line.box == 0 and line.country == 'spain' for line in self.r9c_line_ids):
            to_create.append({
                'dgii_report_id': self.id,
                'box': 0,
                'name': _('REINO DE ESPAÑA'),
                'country': 'spain',
                'display_type': 'line_section',
            })
        for box, name in R9C_SPAIN_BOXES.items():
            add_box(box, name, 'spain')
        add_box(17, _('TOTAL RETENCIONES REINO DE ESPAÑA (Casillas 1 a 16)'), 'spain')

        if not any(line.box == 0 and line.country == 'canada' for line in self.r9c_line_ids):
            to_create.append({
                'dgii_report_id': self.id,
                'box': 0,
                'name': _('CANADÁ'),
                'country': 'canada',
                'display_type': 'line_section',
            })
        for box, name in R9C_CANADA_BOXES.items():
            add_box(box, name, 'canada')
        add_box(34, _('TOTAL RETENCIONES CANADÁ (Casillas 18 a 33)'), 'canada')
        add_box(35, _('TOTAL RETENCIONES SUJETAS A CONVENIOS (Casillas 17+34)'), 'both')

        if to_create:
            R9c.create(to_create)

        spain_total = sum(
            self.r9c_line_ids.filtered(lambda line: line.country == 'spain' and line.box in R9C_SPAIN_BOXES).mapped('tax_amount')
        )
        canada_total = sum(
            self.r9c_line_ids.filtered(lambda line: line.country == 'canada' and line.box in R9C_CANADA_BOXES).mapped('tax_amount')
        )
        for line in self.r9c_line_ids:
            if line.box == 17:
                line.tax_amount = spain_total
            elif line.box == 34:
                line.tax_amount = canada_total
            elif line.box == 35:
                line.tax_amount = spain_total + canada_total
        return spain_total + canada_total

    def _previous_ir17_credit(self):
        self.ensure_one()
        previous = self.search([
            ('company_id', '=', self.company_id.id),
            ('end_date', '<', self.start_date),
            ('state', 'in', ('generated', 'sent')),
        ], order='end_date desc', limit=1)
        if not previous:
            return 0.0
        credit_line = previous.ir17_line_ids.filtered(lambda line: line.box == 34)
        return credit_line.tax_amount if credit_line else 0.0

    def _compute_ir17_lines(self):
        self.ensure_one()
        Ir17 = self.env['dgii.reports.ir17.line']
        Ir17.search([('dgii_report_id', '=', self.id)]).unlink()

        grouped = defaultdict(lambda: {
            'taxable': 0.0,
            'withheld': 0.0,
            'computed': 0.0,
            'invoice_ids': [],
        })
        for line in self.ir6_line_ids:
            grouped[line.concept_code]['taxable'] += line.taxable_amount
            grouped[line.concept_code]['withheld'] += line.withheld_amount
            grouped[line.concept_code]['computed'] += line.computed_tax
            if line.invoice_id:
                grouped[line.concept_code]['invoice_ids'].append(line.invoice_id.id)

        complementary_base = sum(self._ir9_amount_map().values())
        complementary_tax = complementary_base * 0.27
        treaty_tax = sum(
            self.r9c_line_ids.filtered(lambda line: line.box == 35).mapped('tax_amount')
        )

        previous_credit = self.ir17_previous_credit or self._previous_ir17_credit()

        vals_list = [{
            'dgii_report_id': self.id,
            'box': 0,
            'name': _('II. OTRAS RETENCIONES'),
            'display_type': 'line_section',
            'sequence': 0,
        }]

        other_tax_total = 0.0
        other_taxable_total = 0.0
        for box, meta in IR17_BOXES.items():
            data = grouped[box]
            # Declaración jurada: solo lo efectivamente retenido (cruce 606/609).
            tax_amount = data['withheld']
            sworn_taxable = data['taxable'] if data['withheld'] else 0.0
            other_tax_total += tax_amount
            other_taxable_total += sworn_taxable
            vals_list.append({
                'dgii_report_id': self.id,
                'box': box,
                'sequence': box,
                'name': meta['name'],
                'taxable_amount': sworn_taxable,
                'rate': meta['rate'],
                'tax_amount': tax_amount,
                'invoice_ids': [(6, 0, data['invoice_ids'])] if data['invoice_ids'] else False,
            })

        vals_list.append({
            'dgii_report_id': self.id,
            'box': 25,
            'sequence': 25,
            'name': _('TOTAL OTRAS RETENCIONES (Casillas 1 a 24)'),
            'taxable_amount': other_taxable_total,
            'tax_amount': other_tax_total,
            'is_total': True,
        })
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 0,
            'sequence': 26,
            'name': _('III. CONVENIOS Y ACUERDOS INTERNACIONALES'),
            'display_type': 'line_section',
        })
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 26,
            'sequence': 26,
            'name': _('OTRAS RETENCIONES EN CONVENIOS (Casilla 35 del anexo R9C)'),
            'tax_amount': treaty_tax,
        })
        total_other = other_tax_total + treaty_tax
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 0,
            'sequence': 27,
            'name': _('IV. TOTAL DE OTRAS RETENCIONES'),
            'display_type': 'line_section',
        })
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 27,
            'sequence': 27,
            'name': _('TOTAL DE OTRAS RETENCIONES (Casillas 25+26)'),
            'tax_amount': total_other,
            'is_total': True,
        })
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 0,
            'sequence': 28,
            'name': _('V. RETRIBUCIONES COMPLEMENTARIAS'),
            'display_type': 'line_section',
        })
        vals_list.append({
            'dgii_report_id': self.id,
            'box': 28,
            'sequence': 28,
            'name': _('RETRIBUCIONES COMPLEMENTARIAS'),
            'taxable_amount': complementary_base,
            'rate': 0.27,
            'tax_amount': complementary_tax,
        })

        tax_to_pay = total_other + complementary_tax
        net = tax_to_pay - self.ir17_compensable - self.ir17_payments_on_account - previous_credit
        difference = net if net > 0 else 0.0
        new_credit = abs(net) if net < 0 else 0.0
        total_pay = difference + self.ir17_surcharges + self.ir17_interest

        vals_list.extend([
            {
                'dgii_report_id': self.id,
                'box': 0,
                'sequence': 29,
                'name': _('VI. LIQUIDACIÓN'),
                'display_type': 'line_section',
            },
            {
                'dgii_report_id': self.id,
                'box': 29,
                'sequence': 29,
                'name': _('IMPUESTO A PAGAR (Casillas 27+28)'),
                'tax_amount': tax_to_pay,
                'is_total': True,
            },
            {
                'dgii_report_id': self.id,
                'box': 30,
                'sequence': 30,
                'name': _('SALDOS COMPENSABLES AUTORIZADOS (Otros impuestos)'),
                'tax_amount': self.ir17_compensable,
            },
            {
                'dgii_report_id': self.id,
                'box': 31,
                'sequence': 31,
                'name': _('PAGOS COMPUTABLES A CUENTA'),
                'tax_amount': self.ir17_payments_on_account,
            },
            {
                'dgii_report_id': self.id,
                'box': 32,
                'sequence': 32,
                'name': _('SALDO A FAVOR ANTERIOR'),
                'tax_amount': previous_credit,
            },
            {
                'dgii_report_id': self.id,
                'box': 33,
                'sequence': 33,
                'name': _('DIFERENCIA A PAGAR (Si 29-30-31-32 es positivo)'),
                'tax_amount': difference,
                'is_total': True,
            },
            {
                'dgii_report_id': self.id,
                'box': 34,
                'sequence': 34,
                'name': _('NUEVO SALDO A FAVOR (Si 29-30-31-32 es negativo)'),
                'tax_amount': new_credit,
                'is_total': True,
            },
            {
                'dgii_report_id': self.id,
                'box': 0,
                'sequence': 35,
                'name': _('VII. PENALIDADES'),
                'display_type': 'line_section',
            },
            {
                'dgii_report_id': self.id,
                'box': 35,
                'sequence': 35,
                'name': _('RECARGOS'),
                'tax_amount': self.ir17_surcharges,
            },
            {
                'dgii_report_id': self.id,
                'box': 36,
                'sequence': 36,
                'name': _('INTERÉS INDEMNIZATORIO'),
                'tax_amount': self.ir17_interest,
            },
            {
                'dgii_report_id': self.id,
                'box': 0,
                'sequence': 37,
                'name': _('VIII. MONTO A PAGAR'),
                'display_type': 'line_section',
            },
            {
                'dgii_report_id': self.id,
                'box': 37,
                'sequence': 37,
                'name': _('TOTAL A PAGAR (Casillas 33+35+36)'),
                'tax_amount': total_pay,
                'is_total': True,
            },
        ])
        Ir17.create(vals_list)

    def get_ir6_tree_view(self):
        return {
            'name': 'IR-6',
            'view_mode': 'list',
            'res_model': 'dgii.reports.ir6.line',
            'type': 'ir.actions.act_window',
            'view_id': self.env.ref('l10n_do_dgii_reports.dgii_report_ir6_line_tree').id,
            'domain': [('dgii_report_id', '=', self.id)],
        }


class AccountMoveIr17(models.Model):
    _inherit = 'account.move'

    def _is_ir17_source(self):
        self.ensure_one()
        if self.income_withholding:
            return True
        if self._get_isr_tax_lines():
            return True
        if self.ir17_box:
            return True
        return self._is_ir17_exterior_ncf()

    def _get_ir17_source_values(self):
        self.ensure_one()
        isr_lines = self._get_isr_tax_lines()
        box = 0
        if isr_lines:
            box = isr_lines[0].tax_line_id.get_ir17_box()
        if not box and self.ir17_box:
            box = int(self.ir17_box)
        if not box:
            suggested = self._suggest_ir17_box()
            box = int(suggested) if suggested else 0
        if not box:
            return False

        rate = ir17_rate(box)
        if isr_lines:
            taxable = abs(sum(isr_lines.mapped('tax_base_amount'))) or abs(self.amount_untaxed_signed)
            withheld = abs(sum(isr_lines.mapped('balance')))
        else:
            taxable = abs(self.amount_untaxed_signed)
            withheld = abs(self.income_withholding or 0.0)

        computed = taxable * rate
        return {
            'box': box,
            'rate': rate,
            'taxable': taxable,
            'withheld': withheld,
            'computed': computed,
        }


class DgiiReportIr17Line(models.Model):
    _name = 'dgii.reports.ir17.line'
    _description = 'IR-17 Report Line'
    _order = 'sequence, id'

    dgii_report_id = fields.Many2one(
        comodel_name='dgii.reports',
        ondelete='cascade',
        index=True,
    )
    currency_id = fields.Many2one(
        related='dgii_report_id.currency_id',
    )
    sequence = fields.Integer()
    box = fields.Integer(string='Casilla')
    name = fields.Char(string='Concepto')
    taxable_amount = fields.Monetary(string='Monto imponible (RD$)')
    rate = fields.Float(string='Tasa', digits=(16, 4))
    tax_amount = fields.Monetary(string='Impuesto (RD$)')
    is_total = fields.Boolean()
    display_type = fields.Selection(
        selection=[
            ('line_section', 'Section'),
            ('line_note', 'Note'),
        ],
    )
    invoice_ids = fields.Many2many(
        comodel_name='account.move',
        string='Invoices',
    )


class DgiiReportIr6Line(models.Model):
    _name = 'dgii.reports.ir6.line'
    _description = 'IR-6 Other Withholding Detail'
    _order = 'line, id'

    dgii_report_id = fields.Many2one(
        comodel_name='dgii.reports',
        ondelete='cascade',
        index=True,
    )
    currency_id = fields.Many2one(related='dgii_report_id.currency_id')
    line = fields.Integer()
    invoice_date = fields.Date(string='Fecha')
    invoice_month = fields.Integer(string='Mes')
    invoice_day = fields.Integer(string='Día')
    payment_form = fields.Char()
    payment_form_label = fields.Char(string='Forma de pago')
    partner_id = fields.Many2one('res.partner', string='Beneficiario')
    partner_name = fields.Char(string='Nombre del beneficiario')
    rnc_cedula = fields.Char(string='RNC/Cédula o Pasaporte')
    partner_address = fields.Char(string='Dirección')
    concept_code = fields.Integer(string='Cód. concepto')
    concept_name = fields.Char(string='Concepto')
    payment_amount = fields.Monetary(string='Monto del pago (RD$)')
    taxable_amount = fields.Monetary(string='Monto sujeto a retención (RD$)')
    rate = fields.Float(string='Tasa', digits=(16, 4))
    withheld_amount = fields.Monetary(string='Impuesto retenido (RD$)')
    computed_tax = fields.Monetary(string='Impuesto según tasa (RD$)')
    pending_withholding = fields.Boolean(string='Retención no practicada')
    invoice_id = fields.Many2one('account.move')
    credit_note = fields.Boolean()

    def action_view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
            'target': 'current',
        }


class DgiiReportIr9Line(models.Model):
    _name = 'dgii.reports.ir9.line'
    _description = 'IR-9 Complementary Remuneration Line'
    _order = 'box, id'

    dgii_report_id = fields.Many2one(
        comodel_name='dgii.reports',
        ondelete='cascade',
        index=True,
    )
    currency_id = fields.Many2one(related='dgii_report_id.currency_id')
    box = fields.Integer(string='Casilla')
    name = fields.Char(string='Concepto')
    amount = fields.Monetary(string='Monto (RD$)')
    is_total = fields.Boolean()


class DgiiReportR9cLine(models.Model):
    _name = 'dgii.reports.r9c.line'
    _description = 'R9C International Treaty Line'
    _order = 'country, box, id'

    dgii_report_id = fields.Many2one(
        comodel_name='dgii.reports',
        ondelete='cascade',
        index=True,
    )
    currency_id = fields.Many2one(related='dgii_report_id.currency_id')
    box = fields.Integer(string='Casilla')
    name = fields.Char(string='Tipo de renta')
    country = fields.Selection(
        selection=[
            ('spain', 'Reino de España'),
            ('canada', 'Canadá'),
            ('both', 'Total'),
        ],
        string='País',
    )
    taxable_amount = fields.Monetary(string='Monto imponible (RD$)')
    tax_amount = fields.Monetary(string='Impuesto (RD$)')
    display_type = fields.Selection(
        selection=[
            ('line_section', 'Section'),
            ('line_note', 'Note'),
        ],
    )
