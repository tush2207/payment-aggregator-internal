import React from 'react';
import { Grid } from '@mui/material';
import { FolderSharedRounded } from '@mui/icons-material';
import FileUploadOrView from '&src/components/FileUploadOrView';
import { FormSectionHeader } from '&src/features/payment-aggregator/FormSectionHeader';

/**
 * Section 5: Compliance & Verification Documents
 */
export const MerchantDocumentsSection = ({
  formik,
  updateDetails,
  disabled,
  formClosed,
  isBO,
  isRO,
  isZO,
  isCO,
  approvedByCO,
  isAdminViewMode = false,
}) => {
  const { values, errors, touched, setFieldValue } = formik;
  const isExisting = Boolean(updateDetails?.applicationId);
  const roApproved = Boolean(updateDetails?.isReviewByRO);
  const zoApproved = Boolean(updateDetails?.isReviewByZO);
  const isRejected = (updateDetails?.status || '').toLowerCase().includes('reject') || Boolean(updateDetails?.reasonOfRejection);

  // Upload permissions per role:
  // - BO can upload KYC & Customer Application only during new creation.
  // - RO can upload RH Recommendation only before RO approves (and before CO approval / rejection).
  // - ZO can upload ZH Recommendation after RO approves and before ZO approves.
  // - CO can upload/modify until CO approval.
  // - Once approved by CO or rejected or in read-only mode -> completely locked/disabled for all.
  const canBOUpload = Boolean(isBO && !isExisting && !approvedByCO && !isRejected && !isAdminViewMode);
  const canROUpload = Boolean(isRO && !roApproved && !approvedByCO && !isRejected && !isAdminViewMode);
  const canZOUpload = Boolean(isZO && roApproved && !zoApproved && !approvedByCO && !isRejected && !isAdminViewMode);
  const canCOManageDocs = Boolean(isCO && !approvedByCO && !isRejected && !isAdminViewMode);

  return (
    <>
      <FormSectionHeader
        icon={<FolderSharedRounded sx={{ fontSize: 18 }} />}
        title="5. Compliance & Verification Documents"
        subtitle="Mandatory KYC documentation, customer onboarding forms, and internal hierarchy recommendations."
      />

      <Grid item xs={12}>
        <Grid container spacing={2}>
          {/* KYC Document */}
          <Grid item xs={12} sm={6}>
            <FileUploadOrView
              appId={updateDetails?.kycFile}
              touched={touched}
              helperText={errors}
              canUpload={canBOUpload || canCOManageDocs}
              disabled={!canBOUpload && !canCOManageDocs}
              isSubmitted={!canBOUpload && !canCOManageDocs}
              name="kycFile"
              label="KYC Document"
              value={values?.kycFile}
              setFieldValue={setFieldValue}
              required
              formClosed={formClosed}
            />
          </Grid>

          {/* Customer Application */}
          <Grid item xs={12} sm={6}>
            <FileUploadOrView
              appId={updateDetails?.customerApplicationFile}
              touched={touched}
              helperText={errors}
              canUpload={canBOUpload || canCOManageDocs}
              disabled={!canBOUpload && !canCOManageDocs}
              isSubmitted={!canBOUpload && !canCOManageDocs}
              name="customerApplicationFile"
              label="Customer Application"
              value={values?.customerApplicationFile}
              setFieldValue={setFieldValue}
              required
              formClosed={formClosed}
            />
          </Grid>

          {/* RH Recommendation (RO can upload before RO approval, ZO & CO can view; CO can manage before approval) */}
          {(isRO || isZO || isCO || Boolean(updateDetails?.rhRecommendationFile)) && (
            <Grid item xs={12} sm={6}>
              <FileUploadOrView
                appId={updateDetails?.rhRecommendationFile}
                touched={touched}
                helperText={errors}
                canUpload={canROUpload || canCOManageDocs}
                disabled={!canROUpload && !canCOManageDocs}
                isSubmitted={!canROUpload && !canCOManageDocs}
                name="rhRecommendationFile"
                label="RH Recommendation"
                value={values?.rhRecommendationFile}
                setFieldValue={setFieldValue}
                required={false}
                formClosed={formClosed}
              />
            </Grid>
          )}

          {/* ZO Recommendation (ZO can upload after RO approval and before ZO approval, CO can view/manage before approval) */}
          {(isZO || isCO || Boolean(updateDetails?.zhRecommendationFile)) && (
            <Grid item xs={12} sm={6}>
              <FileUploadOrView
                appId={updateDetails?.zhRecommendationFile}
                touched={touched}
                helperText={errors}
                canUpload={canZOUpload || canCOManageDocs}
                disabled={!canZOUpload && !canCOManageDocs}
                isSubmitted={!canZOUpload && !canCOManageDocs}
                name="zhRecommendationFile"
                label="ZO Recommendation"
                value={values?.zhRecommendationFile}
                setFieldValue={setFieldValue}
                required={false}
                formClosed={formClosed}
              />
            </Grid>
          )}

          {/* Customer Acceptance (View/Download only) */}
          {updateDetails?.customerAcceptanceFile && (
            <Grid item xs={12} sm={6}>
              <FileUploadOrView
                appId={updateDetails?.customerAcceptanceFile}
                touched={touched}
                helperText={errors}
                disabled={true}
                isSubmitted={true}
                canUpload={false}
                name="customerAcceptanceFile"
                label="Customer Acceptance"
                value={values?.customerAcceptanceFile}
                setFieldValue={setFieldValue}
                formClosed={formClosed}
              />
            </Grid>
          )}
        </Grid>
      </Grid>
    </>
  );
};

export default MerchantDocumentsSection;
