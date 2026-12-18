import { TCreatedPdf } from 'pdfmake/build/pdfmake';
import { AdditionalDataTypes } from './types/common.types';
import { PEFBasicInvoice } from './types/pef-invoice.types';
export declare function generateBasicPEF(invoice: PEFBasicInvoice, additionalData: AdditionalDataTypes): TCreatedPdf;
