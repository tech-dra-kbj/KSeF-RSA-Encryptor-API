import { Content, ContentTable } from 'pdfmake/interfaces';
import { PEFBasicInvoice, PEFInvoiceInvoiceLine } from '../../types/pef-invoice.types';
export declare function generateInvoiceLine(invoice: PEFBasicInvoice): Content[];
export declare function addInvoiceLineTable(invoice: PEFBasicInvoice): ContentTable;
export declare function addOneInvoiceLine(invoiceLine: PEFInvoiceInvoiceLine): (string | import('pdfmake/interfaces').ContentText | {
    stack: Content[];
})[];
export declare function getNameByCode(code: string): string | undefined;
