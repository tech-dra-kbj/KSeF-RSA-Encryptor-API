import { TCreatedPdf } from 'pdfmake/build/pdfmake';
import { AdditionalDataTypes } from './types/common.types';
import { PEFCorrectiveInvoice } from './types/pef-invoice-corrective.types';
export declare function generateCorrectivePEF(invoice: PEFCorrectiveInvoice, additionalData: AdditionalDataTypes): TCreatedPdf;
