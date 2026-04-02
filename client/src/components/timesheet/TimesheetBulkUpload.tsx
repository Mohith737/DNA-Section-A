import { useMemo, useState } from "react";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { DnaAlert, DnaButton, DnaSection } from "../../design-system";
import {
  ApiError,
  type BulkUploadValidationErrorPayload,
  type TimesheetBulkUploadSuccess,
} from "../../lib/api";

type TimesheetBulkUploadProps = {
  isDisabled: boolean;
  isUploading: boolean;
  onUpload: (file: File) => Promise<TimesheetBulkUploadSuccess>;
};

export function TimesheetBulkUpload({
  isDisabled,
  isUploading,
  onUpload,
}: TimesheetBulkUploadProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [errorPayload, setErrorPayload] = useState<BulkUploadValidationErrorPayload | null>(
    null,
  );
  const [genericError, setGenericError] = useState<string | null>(null);

  const hasValidationErrors = useMemo(
    () => errorPayload !== null && (errorPayload.file_errors.length > 0 || errorPayload.rows.length > 0),
    [errorPayload],
  );

  const handleUpload = async () => {
    if (!selectedFile || isDisabled || isUploading) return;
    setSuccessMessage(null);
    setGenericError(null);
    setErrorPayload(null);

    try {
      const result = await onUpload(selectedFile);
      setSuccessMessage(`Created ${result.created_count} entr${result.created_count === 1 ? "y" : "ies"}.`);
      setSelectedFile(null);
    } catch (error) {
      if (
        error instanceof ApiError &&
        error.status === 422 &&
        typeof error.data === "object" &&
        error.data !== null
      ) {
        setErrorPayload(error.data as BulkUploadValidationErrorPayload);
        return;
      }
      setGenericError("Upload failed. Please try again.");
    }
  };

  return (
    <DnaSection title="Bulk upload (CSV)" data-testid="timesheet-bulk-upload">
      <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
        <Typography variant="body2" color="text.secondary">
          CSV columns: <code>project</code>, <code>date</code>, <code>hours</code>, <code>minutes</code>, optional <code>description</code>.
        </Typography>
        <Typography variant="body2" color="text.secondary">
          <code>project</code> accepts numeric ID or project name (case-insensitive). Row numbers in errors are CSV row numbers where header is row 1.
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Example: <code>Acme Implementation,2026-02-11,1,30,Planning</code>
        </Typography>

        <Box>
          <input
            type="file"
            accept=".csv,text/csv"
            disabled={isDisabled || isUploading}
            data-testid="timesheet-bulk-upload-input"
            onChange={(event) => {
              const file = event.target.files?.[0] ?? null;
              setSelectedFile(file);
            }}
          />
        </Box>

        <Box>
          <DnaButton
            onClick={handleUpload}
            disabled={isDisabled || isUploading || selectedFile === null}
            data-testid="timesheet-bulk-upload-submit"
          >
            {isUploading ? "Uploading…" : "Upload CSV"}
          </DnaButton>
        </Box>

        {successMessage ? (
          <DnaAlert severity="success" data-testid="timesheet-bulk-upload-success">
            {successMessage}
          </DnaAlert>
        ) : null}

        {genericError ? (
          <DnaAlert severity="error" data-testid="timesheet-bulk-upload-error-generic">
            {genericError}
          </DnaAlert>
        ) : null}

        {hasValidationErrors && errorPayload ? (
          <Box data-testid="timesheet-bulk-upload-errors">
            {errorPayload.file_errors.map((fileError, index) => (
              <DnaAlert key={`${fileError}-${index}`} severity="error">
                {fileError}
              </DnaAlert>
            ))}

            <Box component="ul" sx={{ pl: 3, mt: 1, mb: 0 }}>
              {errorPayload.rows.map((rowError) =>
                rowError.errors.map((error, index) => (
                  <li key={`${rowError.row_number}-${error.field}-${index}`}>
                    <Typography variant="body2" color="error" data-testid="timesheet-bulk-upload-row-error">
                      Row {rowError.row_number}: {error.field} - {error.message}
                    </Typography>
                  </li>
                )),
              )}
            </Box>
          </Box>
        ) : null}
      </Box>
    </DnaSection>
  );
}
