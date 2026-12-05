# IR-17 2026 (from July 2026) — official boxes, rates and 606 mappings.

# Official taxable rates for IR-17 versión 2026
IR17_BOXES = {
    1: {
        'name': 'ALQUILERES',
        'rate': 0.15,
        'section': 'other',
    },
    2: {
        'name': 'HONORARIOS POR SERVICIOS INDEPENDIENTES',
        'rate': 0.15,
        'section': 'other',
    },
    3: {
        'name': 'PREMIOS (Ley 253-12)',
        'rate': 0.25,
        'section': 'other',
    },
    4: {
        'name': 'TRANSFERENCIA DE TÍTULO Y PROPIEDADES',
        'rate': 0.02,
        'section': 'other',
    },
    5: {
        'name': 'DIVIDENDOS (Ley 253-12)',
        'rate': 0.10,
        'section': 'other',
    },
    6: {
        'name': 'INTERESES A PERSONAS JURÍDICAS O ENTIDADES NO RESIDENTES (Ley 253-12)',
        'rate': 0.10,
        'section': 'other',
    },
    7: {
        'name': 'INTERESES A PERSONAS JURÍDICAS O ENTIDADES NO RESIDENTES (Ley 57-2007)',
        'rate': 0.05,
        'section': 'other',
    },
    8: {
        'name': 'INTERESES A PERSONAS FÍSICAS NO RESIDENTES (Ley 253-12)',
        'rate': 0.10,
        'section': 'other',
    },
    9: {
        'name': 'INTERESES A PERSONAS FÍSICAS NO RESIDENTES (Leyes 57-2007 y 253-12)',
        'rate': 0.05,
        'section': 'other',
    },
    10: {
        'name': 'REMESAS AL EXTERIOR (Ley 253-12)',
        'rate': 0.27,
        'section': 'other',
    },
    11: {
        'name': 'INTERESES PAGADOS POR ENTIDADES NO FINANCIERAS A PERSONAS FÍSICAS RESIDENTES',
        'rate': 0.10,
        'section': 'other',
    },
    12: {
        'name': 'PAGOS A PROVEEDORES DEL ESTADO (Ley 253-12)',
        'rate': 0.05,
        'section': 'other',
    },
    13: {
        'name': 'JUEGOS TELEFÓNICOS (Norma 08-2011)',
        'rate': 0.05,
        'section': 'other',
    },
    14: {
        'name': 'GANANCIA DE CAPITAL (Norma 07-2011)',
        'rate': 0.01,
        'section': 'other',
    },
    15: {
        'name': 'JUEGOS VÍA INTERNET (Ley 139-11, Art. 7)',
        'rate': 0.10,
        'section': 'other',
    },
    16: {
        'name': 'OTRAS RENTAS (Ley 11-92, Art. 309 Lit. f modificado por Ley 30-26)',
        'rate': 0.15,
        'section': 'other',
    },
    17: {
        'name': 'OTRAS RENTAS (Decreto 139-98, Art. 70 Lit. a y b)',
        'rate': 0.03,
        'section': 'other',
    },
    18: {
        'name': 'OTRAS RETENCIONES (Norma 07-2007 modificado por Ley 30-26)',
        'rate': 0.03,
        'section': 'other',
    },
    19: {
        'name': 'INTERESES PAGADOS POR ENTIDADES FINANCIERAS A PERSONAS JURÍDICAS RESIDENTES (Norma 13-2011)',
        'rate': 0.01,
        'section': 'other',
    },
    20: {
        'name': 'INTERESES PAGADOS POR ENTIDADES FINANCIERAS A PERSONAS FÍSICAS RESIDENTES (Ley 253-12)',
        'rate': 0.10,
        'section': 'other',
    },
    21: {
        'name': 'ADQUISICIÓN DE BIENES DE PERSONAS FÍSICAS DEDICADAS AL SUBSECTOR DE GANADERÍA DE CARNE BOVINA (NORMA 04-25)',
        'rate': 0.01,
        'section': 'other',
    },
    22: {
        'name': 'REGALÍAS O DERECHOS PAGADOS A NO RESIDENTES (Art. 305-1, Ley 30-26)',
        'rate': 0.15,
        'section': 'other',
    },
    23: {
        'name': 'LICENCIAS DE SOFTWARE, PUBLICIDAD EN LÍNEA Y ALMACENAMIENTO DE DATOS A NO RESIDENTES (Art. 305-2, Ley 30-26)',
        'rate': 0.15,
        'section': 'other',
    },
    24: {
        'name': 'REMESAS AL EXTERIOR (Mayores a 1,000 millones - Ley 30-26)',
        'rate': 0.30,
        'section': 'other',
    },
}

IR17_REMESA_THRESHOLD = 1_000_000_000.0

# 606 ISR type → default IR-17 box
ISR_TYPE_TO_IR17 = {
    '01': 1,
    '02': 2,
    '03': 16,
    '04': 17,
    '05': 19,
    '06': 11,
    '07': 12,
    '08': 13,
}

# Keywords on partner/product name for Ley 30-26 digital remittances (box 23)
IR17_DIGITAL_KEYWORDS = (
    'hosting', 'cloud', 'software', 'saas', 'marketing', 'advertis',
    'publicidad', 'analytics', 'digital', 'digitais', 'data', 'almacen',
    'storage', 'license', 'licencia',
)

IR17_BOX_SELECTION = [
    (str(box), '%s. %s' % (box, data['name']))
    for box, data in IR17_BOXES.items()
]

IR9_BOXES = {
    1: 'VEHÍCULOS',
    2: 'VIVIENDAS',
    3: 'PERSONAL DOMÉSTICO',
    4: 'DESCUENTOS ESPECIALES',
    5: 'ASISTENCIA EDUCACIONAL',
    6: 'PRIMA DE SEGUROS DE VIDA',
    7: 'GASTOS PERSONALES',
    8: 'PLANES DE SEGURIDAD SOCIAL',
    9: 'VACACIONES',
    10: 'AFILIACIONES ENTIDADES',
    11: 'OTROS',
}

R9C_SPAIN_BOXES = {
    1: 'RENTAS INMOBILIARIAS',
    2: 'BENEFICIOS EMPRESARIALES',
    3: 'TRANSPORTE MARÍTIMO Y AÉREO',
    4: 'DIVIDENDOS',
    5: 'INTERESES',
    6: 'REGALÍAS',
    7: 'SERVICIOS',
    8: 'GANANCIA DE CAPITAL',
    9: 'SERVICIOS PERSONALES DEPENDIENTES',
    10: 'SERVICIOS PROFESIONALES INDEPENDIENTES',
    11: 'DIRECTORES/CONSEJEROS',
    12: 'ARTISTAS Y DEPORTISTAS',
    13: 'PENSIONES/ANUALIDADES',
    14: 'FUNCIÓN PÚBLICA/SERVICIO GUBERNAMENTAL',
    15: 'ESTUDIANTES',
    16: 'OTRAS RENTAS',
}

R9C_CANADA_BOXES = {
    18: 'RENTAS INMOBILIARIAS',
    19: 'BENEFICIOS EMPRESARIALES',
    20: 'TRANSPORTE MARÍTIMO Y AÉREO',
    21: 'DIVIDENDOS',
    22: 'INTERESES',
    23: 'REGALÍAS',
    24: 'SERVICIOS',
    25: 'GANANCIA DE CAPITAL',
    26: 'SERVICIOS PERSONALES DEPENDIENTES',
    27: 'SERVICIOS PROFESIONALES INDEPENDIENTES',
    28: 'DIRECTORES/CONSEJEROS',
    29: 'ARTISTAS Y DEPORTISTAS',
    30: 'PENSIONES/ANUALIDADES',
    31: 'FUNCIÓN PÚBLICA/SERVICIO GUBERNAMENTAL',
    32: 'ESTUDIANTES',
    33: 'OTRAS RENTAS',
}

PAYMENT_FORM_IR6 = {
    '01': 'EFECTIVO',
    '02': 'CHEQUES/TRANSFERENCIAS/DEPÓSITO',
    '03': 'TARJETA CRÉDITO/DÉBITO',
    '04': 'COMPRA A CRÉDITO',
    '05': 'PERMUTA',
    '06': 'NOTA DE CRÉDITO',
    '07': 'MIXTO',
}


def ir17_rate(box):
    return IR17_BOXES.get(int(box), {}).get('rate', 0.0)


def ir17_box_label(box):
    data = IR17_BOXES.get(int(box))
    return data['name'] if data else ''
