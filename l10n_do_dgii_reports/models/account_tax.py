from odoo import models, fields, api
from odoo.tools import config

from .ir17_constants import IR17_BOX_SELECTION, ISR_TYPE_TO_IR17

# l10n_do_accounting purchase_tax_type -> DGII report type
PURCHASE_TO_DGII = {'itbis': 'itbis', 'ritbis': 'ritbis', 'isr': 'isr', 'rext': 'rext'}


class AccountTax(models.Model):
    _inherit = 'account.tax'

    l10n_do_tax_type = fields.Selection(
        selection=[
            ('itbis', 'ITBIS'),
            ('ritbis', 'ITBIS Withholding'),
            # TODO: investigate Subject to proportionality
            #('prop', 'Subject to proportionality'),
            # ITBIS of purchases carried to cost/expense (606 column 16)
            ('itbis_cost', 'ITBIS carried to cost'),
            ('isr', 'ISR Withholding'),
            ('isc', 'Selective Consumption Tax (SCT)'),
            ('other', 'Other taxes'),
            ('tip', 'Legal tip'),
            ('rext', 'Overseas payments (law 253-12)'),
            ('none', 'Non deductible')
        ],
        default="none",
        string="Tax DGII Type",
    )
    isr_retention_type = fields.Selection(
        selection=[
            ('01', 'Rentals'),
            ('02', 'Fees for Services'),
            ('03', 'Other Incomes'),
            ('04', 'Presumed Income'),
            ('05', 'Interest Paid to Legal Entities'),
            ('06', 'Interests Paid to Individuals'),
            ('07', 'Withholding by State Providers'),
            ('08', 'Mobile Games')
        ],
        string="ISR Withholding Type",
    )
    ir17_box = fields.Selection(
        selection=IR17_BOX_SELECTION,
        string="IR-17 Box",
        help="Casilla del IR-17 2026 a la que tributa esta retención de ISR.",
    )

    @api.onchange('purchase_tax_type')
    def _onchange_purchase_tax_type_dgii(self):
        """The purchase type of l10n_do_accounting fills the DGII type if empty."""
        for tax in self:
            if tax.purchase_tax_type in PURCHASE_TO_DGII and tax.l10n_do_tax_type in (False, 'none'):
                tax.l10n_do_tax_type = PURCHASE_TO_DGII[tax.purchase_tax_type]

    @api.model
    def _configure_dgii_tax_types(self):
        """Configure DGII tax types for Dominican taxes"""
        # Mapping of tax external IDs to their DGII configuration
        dgii_config = {
            # Sales taxes
            'l10n_do.tax_0_sale': {'l10n_do_tax_type': 'none'},
            'l10n_do.tax_18_sale': {'l10n_do_tax_type': 'itbis'},
            'l10n_do.tax_tip_sale': {'l10n_do_tax_type': 'tip'},
            'l10n_do.tax_18_of_10': {'l10n_do_tax_type': 'itbis'},
            
            # Purchase taxes
            'l10n_do.tax_0_purch': {'l10n_do_tax_type': 'none'},
            'l10n_do.tax_18_purch': {'l10n_do_tax_type': 'itbis'},
            'l10n_do.tax_16_purch': {'l10n_do_tax_type': 'itbis'},
            'l10n_do.tax_9_purch': {'l10n_do_tax_type': 'itbis'},
            'l10n_do.tax_8_purch': {'l10n_do_tax_type': 'itbis'},
            'l10n_do.tax_tip_purch': {'l10n_do_tax_type': 'tip'},
            'l10n_do.tax_18_purch_serv': {'l10n_do_tax_type': 'itbis'},
            'l10n_do.tax_18_importation': {'l10n_do_tax_type': 'itbis'},
            # ITBIS carried to cost ("18% Cost Good" / "18% Cost Serv.")
            'l10n_do.tax_18_property_cost': {'l10n_do_tax_type': 'itbis_cost'},
            'l10n_do.tax_18_serv_cost': {'l10n_do_tax_type': 'itbis_cost'},

            # Other taxes
            'l10n_do.tax_0015_bank': {'l10n_do_tax_type': 'other'},
            'l10n_do.tax_10_telco': {'l10n_do_tax_type': 'isc'},
            'l10n_do.tax_2_telco': {'l10n_do_tax_type': 'other'},
            
            # Retention taxes
            'l10n_do.ret_100_tax_security': {'l10n_do_tax_type': 'ritbis'},
            'l10n_do.ret_100_tax_nonprofit': {'l10n_do_tax_type': 'ritbis'},
            'l10n_do.ret_100_tax_person': {'l10n_do_tax_type': 'ritbis'},
            'l10n_do.ret_30_tax_moral': {'l10n_do_tax_type': 'ritbis'},
            'l10n_do.ret_30_tax_freelance': {'l10n_do_tax_type': 'ritbis'},
            'l10n_do.ret_75_tax_nonformal': {'l10n_do_tax_type': 'ritbis'},
            
            # Income retention taxes with ISR types and IR-17 2026 boxes
            'l10n_do.ret_10_income_person': {
                'l10n_do_tax_type': 'isr', 'isr_retention_type': '02', 'ir17_box': '2',
            },
            'l10n_do.ret_10_income_rent': {
                'l10n_do_tax_type': 'isr', 'isr_retention_type': '01', 'ir17_box': '1',
            },
            'l10n_do.ret_10_income_dividend': {
                'l10n_do_tax_type': 'isr', 'isr_retention_type': '03', 'ir17_box': '5',
            },
            'l10n_do.ret_2_income_person': {
                'l10n_do_tax_type': 'isr', 'isr_retention_type': '03', 'ir17_box': '18',
            },
            'l10n_do.ret_2_income_transfer': {
                'l10n_do_tax_type': 'isr', 'isr_retention_type': '03', 'ir17_box': '4',
            },
            'l10n_do.ret_27_income_remittance': {
                'l10n_do_tax_type': 'rext', 'isr_retention_type': '03', 'ir17_box': '10',
            },
            'l10n_do.ret_5_income_gov': {
                'l10n_do_tax_type': 'isr', 'isr_retention_type': '07', 'ir17_box': '12',
            },
        }
        
        # Also try to find taxes by name patterns if external IDs don't work
        name_patterns = {
            # ITBIS taxes
            ('18%', 'sale'): 'itbis',
            ('18%', 'purchase'): 'itbis',
            ('16%', 'purchase'): 'itbis',
            ('9%', 'purchase'): 'itbis',
            ('8%', 'purchase'): 'itbis',
            ('0%', 'exempt'): 'none',
            
            # Tip taxes
            ('propina', 'tip'): 'tip',
            ('10%', 'propina'): 'tip',
            
            # Other patterns
            ('0.15%', 'bank'): 'other',
            ('telco', '10%'): 'isc',
            ('telco', '2%'): 'other',
        }
        
        # Try to configure using external IDs first.
        # Since Odoo 17 the chart creates taxes as account.<company_id>_<xmlid>.
        ChartTemplate = self.env['account.chart.template'].with_company(self.env.company)
        for external_id, config_values in dgii_config.items():
            try:
                tax = ChartTemplate.ref(external_id.split('.', 1)[1], raise_if_not_found=False) \
                    or self.env.ref(external_id, raise_if_not_found=False)
                if tax:
                    tax.write(config_values)
            except Exception:
                # If tax doesn't exist, skip it
                continue

        # Taxes already typed in l10n_do_accounting (purchase_tax_type)
        for tax in self.search([
            ('company_id', '=', self.env.company.id),
            ('l10n_do_tax_type', 'in', (False, 'none')),
            ('purchase_tax_type', 'in', list(PURCHASE_TO_DGII)),
        ]):
            tax.l10n_do_tax_type = PURCHASE_TO_DGII[tax.purchase_tax_type]

        # Fallback: configure by name patterns for existing taxes
        all_taxes = self.search([('company_id', '=', self.env.company.id)])
        for tax in all_taxes:
            tax_name = tax.name.lower()
            tax_description = (tax.description or '').lower()
            
            # Check for ITBIS taxes
            if tax.amount > 0 and any(pattern in tax_name for pattern in ['18%', '16%', '9%', '8%']) and 'itbis' in tax_name:
                if not tax.l10n_do_tax_type or tax.l10n_do_tax_type == 'none':
                    tax.l10n_do_tax_type = 'itbis'
            
            # Check for tip taxes
            elif 'propina' in tax_name or 'tip' in tax_name:
                if not tax.l10n_do_tax_type or tax.l10n_do_tax_type == 'none':
                    tax.l10n_do_tax_type = 'tip'
            
            # Check for exempt taxes (amount 0: "-30%" / "-100%" also contain "0%")
            elif not tax.amount and any(pattern in tax_name for pattern in ['exempt', 'exento', '0%']) and 'itbis' in tax_name:
                tax.l10n_do_tax_type = 'none'
            
            # Check for retention taxes (name patterns used by l10n_do)
            elif any(pattern in tax_name for pattern in [
                'ret', 'retention', 'withhold', 'isr', '-10%', '-2%', '-27%', '-5%', '-100%', '-30%', '-75%',
            ]):
                if 'itbis' in tax_name:
                    if not tax.l10n_do_tax_type or tax.l10n_do_tax_type == 'none':
                        tax.l10n_do_tax_type = 'ritbis'
                elif 'isr' in tax_name or 'income' in tax_name:
                    values = self._ir17_values_from_tax_name(tax_name, tax.amount)
                    if tax.ir17_box:
                        values.pop('ir17_box', None)
                    if tax.l10n_do_tax_type in ('isr', 'rext'):
                        values.pop('l10n_do_tax_type', None)
                    if tax.isr_retention_type:
                        values.pop('isr_retention_type', None)
                    if values:
                        tax.write(values)

    @api.model
    def _ir17_values_from_tax_name(self, tax_name, amount=0):
        """Map standard Dominican ISR tax names to 606 type + IR-17 2026 box."""
        rate = abs(amount or 0)
        values = {'l10n_do_tax_type': 'isr'}
        if 'rent' in tax_name:
            values.update(isr_retention_type='01', ir17_box='1')
        elif any(token in tax_name for token in ('fee', 'honor', 'person')) and 'gov' not in tax_name:
            values.update(isr_retention_type='02', ir17_box='2')
        elif any(token in tax_name for token in ('gov', 'government', 'state')):
            values.update(isr_retention_type='07', ir17_box='12')
        elif 'mat' in tax_name or 'transfer' in tax_name:
            values.update(isr_retention_type='03', ir17_box='4')
        elif 'dividend' in tax_name:
            values.update(isr_retention_type='03', ir17_box='5')
        elif any(token in tax_name for token in (
            'digital', 'software', 'hosting', 'publicidad', 'advertis',
            'almacen', 'storage', 'saas', 'cloud',
        )):
            values.update(l10n_do_tax_type='rext', isr_retention_type='03', ir17_box='23')
        elif any(token in tax_name for token in ('remit', '253-12')) and rate >= 20:
            values.update(l10n_do_tax_type='rext', isr_retention_type='03', ir17_box='10')
        elif '253-12' in tax_name and abs(rate - 10) < 0.5:
            values.update(isr_retention_type='03', ir17_box='5')
        elif 'n07-07' in tax_name or '07-07' in tax_name:
            values.update(isr_retention_type='03', ir17_box='18')
        else:
            values.update(
                isr_retention_type='03',
                ir17_box=str(self._ir17_box_from_isr_type('03', rate)),
            )
        return values

    @api.model
    def _ir17_box_from_isr_type(self, isr_type, rate=0):
        if isr_type in ISR_TYPE_TO_IR17:
            box = ISR_TYPE_TO_IR17[isr_type]
            if isr_type == '03':
                if abs(rate - 27) < 0.6:
                    return 10
                if abs(rate - 25) < 0.6:
                    return 3
                if abs(rate - 2) < 0.3:
                    return 4
                if abs(rate - 10) < 0.6:
                    return 5
                if abs(rate - 3) < 0.3:
                    return 18
                if abs(rate - 1) < 0.3:
                    return 14
            if isr_type == '05' and rate >= 5:
                return 6
            if isr_type == '06' and abs(rate - 10) < 0.6:
                return 20
            return box
        return 16

    def get_ir17_box(self):
        self.ensure_one()
        if self.ir17_box:
            return int(self.ir17_box)
        if self.l10n_do_tax_type == 'rext':
            return 10
        return self._ir17_box_from_isr_type(
            self.isr_retention_type or '03',
            abs(self.amount or 0),
        )
