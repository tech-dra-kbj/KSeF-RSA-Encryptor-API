import { Content } from 'pdfmake/interfaces';
import { PEFSpecInvoice } from '../../types/pef-invoice-spec.types';
import { PEFCorrectiveInvoice } from '../../types/pef-invoice-corrective.types';
export declare function generateAccountReckoning(invoice: PEFCorrectiveInvoice | PEFSpecInvoice): Content[];
