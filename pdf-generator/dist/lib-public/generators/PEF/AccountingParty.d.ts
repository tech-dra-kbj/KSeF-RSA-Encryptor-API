import { Content } from 'pdfmake/interfaces';
import { AccountingType } from '../../types/pef.types';
import { Party } from '../../types/pef-invoice.types';
export declare function generateAccountingParty(party: Party | undefined, type: AccountingType): Content[];
