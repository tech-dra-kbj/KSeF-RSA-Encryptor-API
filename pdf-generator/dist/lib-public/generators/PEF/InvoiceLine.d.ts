import { Content } from 'pdfmake/interfaces';
import { PEFCorrectiveInvoice } from '../../types/pef-invoice-corrective.types';
import { SectionType } from '../../../shared/enums/pef-invoice.enum';
import { PEFBasicInvoice } from '../../types/pef-invoice.types';
import { PEFSpecInvoice } from '../../types/pef-invoice-spec.types';
export declare function generateInvoiceLine(invoice: PEFCorrectiveInvoice | PEFSpecInvoice | PEFBasicInvoice, sectionType: SectionType): Content[];
