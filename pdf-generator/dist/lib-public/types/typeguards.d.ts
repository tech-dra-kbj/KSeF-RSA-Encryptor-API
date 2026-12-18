import { PEFBasicInvoice } from './pef-invoice.types';
import { PEFCorrectiveInvoice } from './pef-invoice-corrective.types';
import { PEFSpecInvoice } from './pef-invoice-spec.types';
export type PEFInvoice = PEFBasicInvoice | PEFCorrectiveInvoice | PEFSpecInvoice;
export declare function isPEFBasic(invoice: PEFInvoice): invoice is PEFBasicInvoice;
export declare function isPEFCorrective(invoice: PEFInvoice): invoice is PEFCorrectiveInvoice;
