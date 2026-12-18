import { AdditionalDataTypes } from './types/common.types';
export declare function generatePDFUPO(file: File, additionalData?: Pick<AdditionalDataTypes, 'watermark' | 'creator'>): Promise<Blob>;
