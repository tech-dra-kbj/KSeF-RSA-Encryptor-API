import { Content } from 'pdfmake/interfaces';
import { AdditionalDataTypes } from '../../types/common.types';
import { CustomizationID } from '../../types/pef-invoice.types';
export declare function generateFooter(additionalData: AdditionalDataTypes, CustomizationID: CustomizationID): Content[];
