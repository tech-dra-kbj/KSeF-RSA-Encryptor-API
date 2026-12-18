import { Content } from 'pdfmake/interfaces';
import { PEFBasicInvoice, PEFInvoicePaymentMean } from '../../types/pef-invoice.types';
import { PEFSpecInvoice } from '../../types/pef-invoice-spec.types';
import { PEFCorrectiveInvoice } from '../../types/pef-invoice-corrective.types';
export declare function generatePayment(invoice: PEFBasicInvoice | PEFCorrectiveInvoice | PEFSpecInvoice): Content[];
export declare function addPaymentMeansTable(paymentMeans: PEFInvoicePaymentMean): Content[];
