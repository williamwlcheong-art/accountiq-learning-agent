export const ALLOWED_FINANCIAL_FILE_EXTENSIONS = [".pdf", ".xlsx", ".xlsm", ".docx"] as const;
export const FINANCIAL_FILE_ACCEPT = ALLOWED_FINANCIAL_FILE_EXTENSIONS.join(",");
export const MAX_FINANCIAL_UPLOAD_FILES = 8;
export const MAX_FINANCIAL_FILE_BYTES = 25 * 1024 * 1024;
export const MAX_FINANCIAL_UPLOAD_BYTES = 100 * 1024 * 1024;

export function formatFinancialUploadSize(bytes: number) {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function fileExtension(filename: string) {
  const dotIndex = filename.lastIndexOf(".");
  return dotIndex >= 0 ? filename.slice(dotIndex).toLowerCase() : "";
}

export function validateFinancialFile(file: File) {
  const extension = fileExtension(file.name);
  if (extension === ".xls") {
    return `${file.name}: Recalculate and save this legacy workbook as .xlsx before uploading.`;
  }
  if (!ALLOWED_FINANCIAL_FILE_EXTENSIONS.includes(extension as (typeof ALLOWED_FINANCIAL_FILE_EXTENSIONS)[number])) {
    return `Only PDF, Excel, and Word files are accepted. Got: ${extension || "unknown"}.`;
  }
  if (file.size === 0) {
    return `${file.name} is empty. Choose a statement containing data.`;
  }
  if (file.size > MAX_FINANCIAL_FILE_BYTES) {
    return `${file.name} is ${formatFinancialUploadSize(file.size)}. Each financial statement must be 25 MB or smaller.`;
  }
  return "";
}

export function validateFinancialFiles(files: File[]) {
  if (files.length > MAX_FINANCIAL_UPLOAD_FILES) {
    return `Choose up to ${MAX_FINANCIAL_UPLOAD_FILES} financial statement files at a time.`;
  }
  const invalidFile = files.find((file) => validateFinancialFile(file));
  if (invalidFile) return validateFinancialFile(invalidFile);

  const totalSize = files.reduce((sum, file) => sum + file.size, 0);
  if (totalSize > MAX_FINANCIAL_UPLOAD_BYTES) {
    return `These files total ${formatFinancialUploadSize(totalSize)}. Upload up to 100 MB at a time; remove some files and submit the rest separately.`;
  }
  return "";
}
