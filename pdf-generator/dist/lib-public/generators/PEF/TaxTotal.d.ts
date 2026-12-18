import { Content } from 'pdfmake/interfaces';
import { Code, PEFInvoiceTaxTotal } from '../../types/pef-invoice.types';
export declare function generateTaxTotal(input?: PEFInvoiceTaxTotal[] | PEFInvoiceTaxTotal | undefined, documentCurrencyCode?: Code): Content[];
