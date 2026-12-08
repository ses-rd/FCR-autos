#  Copyright (c) 2018 - Indexa SRL. (https://www.indexa.do) <info@indexa.do>
#  See LICENSE file for full licensing details.

from werkzeug.utils import redirect
from odoo.http import request, Controller, route


class DgiiReportsControllers(Controller):

    @route(['/dgii_reports/<ncf_rnc>'], type='http', auth='user')
    def redirect_link(self, ncf_rnc):

        env = request.env
        base_url = env['ir.config_parameter'].sudo().get_param('web.base.url')
        ref = str(ncf_rnc or '')
        prefix = ref[:1].upper()

        # Classic NCF (B*) and e-NCF (E*)
        if prefix in ('B', 'E'):
            invoice_id = env['account.move'].search([
                ('l10n_latam_document_number', '=', ref)
            ], limit=1)
            if invoice_id:
                action_map = {
                    'out_invoice': 'account.action_move_out_invoice_type',
                    'in_invoice': 'account.action_move_in_invoice_type',
                    'out_refund': 'account.action_move_out_refund_type',
                    'in_refund': 'account.action_move_in_refund_type',
                }
                action_xmlid = action_map.get(invoice_id.move_type)
                if action_xmlid:
                    action = request.env.ref(action_xmlid)
                    url = (
                        "%s/web#id=%s&action=%s&model=account.move&view_type=form"
                        % (base_url, invoice_id.id, action.id)
                    )
                else:
                    url = (
                        "%s/web#id=%s&model=account.move&view_type=form"
                        % (base_url, invoice_id.id)
                    )
                return redirect(url)

            return redirect(base_url)

        partner_id = env['res.partner'].search([('vat', '=', ref)], limit=1)
        if partner_id:
            url = "%s/web#id=%s&model=res.partner&view_type=form" % (
                base_url, partner_id.id)
            return redirect(url)

        return redirect(base_url)
