import { Content } from 'pdfmake';
import { Contact, CustomizationID } from '../../../types/pef-invoice.types';
export declare function createContact(contact?: Contact, EndpointID?: CustomizationID): Content[];
