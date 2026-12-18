import { default as FormatTyp } from '../../shared/enums/common.enum';
import { ExtensionContent, InvoiceLine, PEFCorrectiveInvoice, UBLExtension } from './pef-invoice-corrective.types';
import { PEFSpecInvoice } from './pef-invoice-spec.types';
import { PEFBasicInvoice } from './pef-invoice.types';
import { SectionType } from '../../shared/enums/pef-invoice.enum';
export declare enum PEFType {
    Basic = 1,// Basic
    Corrective = 2,// Corrective
    Specialized = 3
}
export type AccountingType = 'Supplier' | 'Customer' | 'Issuer';
export type PEFTable = Record<string, PEFTableCell[] | PEFTableCell[][]>;
export interface PEFTableCell {
    value: PEFTextCell[];
    style: CellStyle;
    colSpan?: number;
    rowSpan?: number;
}
export interface PEFTextCell {
    text: string;
    currency?: string;
    format?: FormatTyp | FormatTyp[];
}
export type CellStyle = 'inline' | 'valueLabel' | 'labelValueInline';
export type ExtensionOne = ExtensionContent;
export type ExtensionTwo = ExtensionContent;
export type ExtensionThree = ExtensionContent;
export type ExtensionFour = ExtensionContent;
export declare function getUBLExtensionArray(invoice: PEFCorrectiveInvoice | PEFSpecInvoice | PEFBasicInvoice): UBLExtension[];
export declare function getExtensionOne(UBLExtensionArray: UBLExtension[]): ExtensionOne | undefined;
export declare function getExtensionTwo(UBLExtensionArray: UBLExtension[]): ExtensionTwo | undefined;
export declare function getExtensionThree(UBLExtensionArray: UBLExtension[]): ExtensionThree | undefined;
export declare function getExtensionFour(UBLExtensionArray: UBLExtension[]): ExtensionFour | undefined;
export interface ColumnDef<T> {
    key: keyof PEFTable;
    isVisible: (invoice: PEFCorrectiveInvoice | PEFSpecInvoice | PEFBasicInvoice) => boolean;
    render: (row: T, metaData: {
        invoice: PEFCorrectiveInvoice | PEFSpecInvoice | PEFBasicInvoice;
        sectionType: SectionType;
        grossData: InvoiceLine | undefined;
    }) => any;
}
