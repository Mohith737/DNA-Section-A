import Dialog from "@mui/material/Dialog";
import DialogTitle from "@mui/material/DialogTitle";
import DialogContent from "@mui/material/DialogContent";
import DialogActions from "@mui/material/DialogActions";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import {
  DnaButton,
  DnaFormField,
  DnaTextField,
} from "../../design-system";

type TimesheetExportDialogProps = {
  initialFrom: string;
  initialTo: string;
  isExporting: boolean;
  onExport: (fromDate: string, toDate: string) => void;
};

/**
 * Export button with a date-range dialog.
 */
export function TimesheetExportDialog({
  initialFrom,
  initialTo,
  isExporting,
  onExport,
}: TimesheetExportDialogProps) {
  const [open, setOpen] = useState(false);
  const [fromDate, setFromDate] = useState(initialFrom);
  const [toDate, setToDate] = useState(initialTo);

  const isInvalidRange =
    fromDate.length === 0 || toDate.length === 0 || fromDate > toDate;

  const handleOpen = () => setOpen(true);
  const handleClose = () => setOpen(false);
  const handleConfirm = () => {
    onExport(fromDate, toDate);
    setOpen(false);
  };

  return (
    <>
      <DnaButton
        size="small"
        onClick={handleOpen}
        disabled={isExporting}
        data-testid="timesheet-export-button"
      >
        Export CSV
      </DnaButton>

      <Dialog
        open={open}
        onClose={handleClose}
        maxWidth="sm"
        fullWidth
        data-testid="timesheet-export-dialog"
      >
        <DialogTitle>Export entries</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Choose a date range to export.
          </Typography>
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
              gap: 2,
            }}
          >
            <DnaFormField label="From">
              <DnaTextField
                type="date"
                value={fromDate}
                onChange={(e) => setFromDate(e.target.value)}
                data-testid="timesheet-export-from"
              />
            </DnaFormField>
            <DnaFormField label="To">
              <DnaTextField
                type="date"
                value={toDate}
                onChange={(e) => setToDate(e.target.value)}
                data-testid="timesheet-export-to"
              />
            </DnaFormField>
          </Box>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <DnaButton variant="text" onClick={handleClose}>
            Cancel
          </DnaButton>
          <DnaButton
            onClick={handleConfirm}
            disabled={isExporting || isInvalidRange}
            data-testid="timesheet-export-confirm"
          >
            {isExporting ? "Exporting\u2026" : "Export"}
          </DnaButton>
        </DialogActions>
      </Dialog>
    </>
  );
}
