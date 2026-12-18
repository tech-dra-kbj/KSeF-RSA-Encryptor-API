import { TCreatedPdf } from 'pdfmake/build/pdfmake';
import { AdditionalDataTypes } from './types/common.types';
import { PEFSpecInvoice } from './types/pef-invoice-spec.types';
export declare function generateSpecPEF(invoice: PEFSpecInvoice, additionalData: AdditionalDataTypes): TCreatedPdf;
