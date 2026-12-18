import { Content } from 'pdfmake/interfaces';
import { PEFBasicInvoice } from '../../types/pef-invoice.types';
import { PEFCorrectiveInvoice } from '../../types/pef-invoice-corrective.types';
export declare function generateTaxRepresentativeParty(invoice: PEFBasicInvoice | PEFCorrectiveInvoice): Content[];
