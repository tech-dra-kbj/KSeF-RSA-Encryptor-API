import { Content } from 'pdfmake/interfaces';
import { PEFBasicInvoice } from '../../types/pef-invoice.types';
import { PEFCorrectiveInvoice } from '../../types/pef-invoice-corrective.types';
import { SectionType } from '../../../shared/enums/pef-invoice.enum';
export declare function generateLegalMonetaryTotal(invoice: PEFBasicInvoice | PEFCorrectiveInvoice, sectionType: SectionType): Content;
