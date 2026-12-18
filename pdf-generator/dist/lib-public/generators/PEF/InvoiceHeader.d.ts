import { Content } from 'pdfmake/interfaces';
import { PEFBasicInvoice } from '../../types/pef-invoice.types';
import { PEFCorrectiveInvoice } from '../../types/pef-invoice-corrective.types';
export declare function generateInvoiceHeader(invoice: PEFBasicInvoice | PEFCorrectiveInvoice, numberKSeF: string): Content[];
