/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component } from "@odoo/owl";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

/**
 * Char field widget that renders its value as a link pointing to the
 * `/dgii_reports/<value>` controller. In edit mode it behaves like a normal
 * text input.
 */
export class UrlDgiiReportsField extends Component {
    static template = "l10n_do_dgii_reports.UrlDgiiReportsField";
    static props = { ...standardFieldProps };

    get value() {
        return this.props.record.data[this.props.name] || "";
    }

    get href() {
        return `/dgii_reports/${this.value}`;
    }

    onChange(ev) {
        this.props.record.update({ [this.props.name]: ev.target.value });
    }
}

export const urlDgiiReportsField = {
    component: UrlDgiiReportsField,
    displayName: "DGII URL",
    supportedTypes: ["char"],
};

registry.category("fields").add("dgii_reports_url", urlDgiiReportsField);
