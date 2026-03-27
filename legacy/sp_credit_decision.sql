-- ============================================================================
-- Credit Decisioning Stored Procedure (LEGACY - SQL Server)
--
-- Original system: SQL Server 2016
-- Author: DBA Team
-- Last Modified: 2021-03-15
-- Status: DEPRECATED - Migrated to Python FastAPI service
--
-- This stored procedure was the original credit decisioning engine.
-- It has been replaced by the Python codebase in /src/.
-- Kept for reference during migration validation.
-- ============================================================================

CREATE PROCEDURE [dbo].[sp_credit_decision]
    @ApplicationID VARCHAR(20),
    @ApplicantID VARCHAR(20),
    @AnnualIncome DECIMAL(12,2),
    @MonthlyHousingPayment DECIMAL(10,2),
    @LoanAmountRequested DECIMAL(12,2),
    @VehicleValue DECIMAL(12,2),
    @TermMonths INT,
    @DealerID VARCHAR(20),
    @CoApplicantFlag BIT = 0,
    @CoApplicantIncome DECIMAL(12,2) = 0
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @FICOScore INT;
    DECLARE @DTIRatio DECIMAL(6,4);
    DECLARE @LTV DECIMAL(6,2);
    DECLARE @CreditTier CHAR(1);
    DECLARE @BaseRate DECIMAL(5,2);
    DECLARE @FinalRate DECIMAL(5,2);
    DECLARE @MonthlyPayment DECIMAL(10,2);
    DECLARE @Decision VARCHAR(20);
    DECLARE @DerogatoryMarks INT;
    DECLARE @TotalMonthlyDebt DECIMAL(10,2);
    DECLARE @GrossMonthlyIncome DECIMAL(10,2);
    DECLARE @DealerTier VARCHAR(20);
    DECLARE @DealerMarkupBPS INT;
    DECLARE @LTVBand VARCHAR(10);
    DECLARE @LastDeclineDate DATETIME;

    -- ────────────────────────────────────────────────────────────────────
    -- Step 1: Retrieve FICO Score from Bureau Cache
    -- ────────────────────────────────────────────────────────────────────
    SELECT @FICOScore = fico_score
    FROM dbo.credit_bureau_cache
    WHERE applicant_id = @ApplicantID
    AND pull_date >= DATEADD(DAY, -30, GETDATE());  -- Use recent pull only

    IF @FICOScore IS NULL
    BEGIN
        -- Trigger new bureau pull
        EXEC dbo.sp_pull_credit_bureau @ApplicantID;

        SELECT @FICOScore = fico_score
        FROM dbo.credit_bureau_cache
        WHERE applicant_id = @ApplicantID;
    END

    -- ────────────────────────────────────────────────────────────────────
    -- Step 2: Calculate DTI
    -- ────────────────────────────────────────────────────────────────────
    SELECT @TotalMonthlyDebt = SUM(monthly_payment)
    FROM dbo.credit_bureau_trades
    WHERE applicant_id = @ApplicantID
    AND status NOT IN ('closed', 'paid');

    SET @TotalMonthlyDebt = ISNULL(@TotalMonthlyDebt, 0) + @MonthlyHousingPayment;
    SET @GrossMonthlyIncome = @AnnualIncome / 12.0;

    IF @CoApplicantFlag = 1
        SET @GrossMonthlyIncome = @GrossMonthlyIncome + (@CoApplicantIncome / 12.0);

    SET @DTIRatio = @TotalMonthlyDebt / NULLIF(@GrossMonthlyIncome, 0);

    -- ────────────────────────────────────────────────────────────────────
    -- Step 3: 30-Day Cooling Off Period
    --
    -- If the applicant was declined within the last 30 days,
    -- automatically reject without further processing.
    -- This prevents application churning and protects bureau pull costs.
    -- ────────────────────────────────────────────────────────────────────
    SELECT @LastDeclineDate = MAX(decision_date)
    FROM dbo.decision_history
    WHERE applicant_id = @ApplicantID
    AND decision = 'DECLINED';

    IF @LastDeclineDate IS NOT NULL AND DATEDIFF(DAY, @LastDeclineDate, GETDATE()) < 30
    BEGIN
        INSERT INTO dbo.decision_log (application_id, decision, decline_reason, decision_date)
        VALUES (@ApplicationID, 'DECLINED',
                'Application rejected: 30-day cooling-off period active. Last decline: ' +
                CONVERT(VARCHAR, @LastDeclineDate, 120),
                GETDATE());

        SELECT 'DECLINED' AS Decision,
               'Cooling-off period: Applicant was declined on ' +
               CONVERT(VARCHAR, @LastDeclineDate, 120) +
               '. Must wait 30 days before reapplying.' AS Reason;
        RETURN;
    END

    -- ────────────────────────────────────────────────────────────────────
    -- Step 4: Derogatory Mark Count
    -- ────────────────────────────────────────────────────────────────────
    SELECT @DerogatoryMarks = COUNT(*)
    FROM dbo.credit_bureau_trades
    WHERE applicant_id = @ApplicantID
    AND status IN ('collections', 'chargeoff', 'late_90', 'late_60');

    -- ────────────────────────────────────────────────────────────────────
    -- Step 5: Tier Assignment
    -- ────────────────────────────────────────────────────────────────────
    IF @FICOScore >= 720 AND @DTIRatio <= 0.45 AND @DerogatoryMarks <= 1
        SET @CreditTier = 'A';
    ELSE IF @FICOScore >= 680 AND @DTIRatio <= 0.50 AND @DerogatoryMarks <= 2
        SET @CreditTier = 'B';
    ELSE IF @FICOScore >= 640 AND @DTIRatio <= 0.55 AND @DerogatoryMarks <= 3
        SET @CreditTier = 'C';
    ELSE IF @FICOScore >= 600 AND @DTIRatio <= 0.60 AND @DerogatoryMarks <= 5
        SET @CreditTier = 'D';
    ELSE
        SET @CreditTier = 'E';

    -- ────────────────────────────────────────────────────────────────────
    -- Step 6: Calculate LTV and Apply Subprime LTV Caps
    --
    -- Subprime borrowers (Tier D and E) have maximum LTV limits:
    --   Tier D: Maximum 120% LTV
    --   Tier E: Maximum 100% LTV
    -- If LTV exceeds these caps, the application is automatically declined.
    -- This protects against excessive loss severity on subprime defaults.
    -- ────────────────────────────────────────────────────────────────────
    SET @LTV = (@LoanAmountRequested / NULLIF(@VehicleValue, 0)) * 100;

    IF @CreditTier = 'D' AND @LTV > 120.00
    BEGIN
        INSERT INTO dbo.decision_log (application_id, decision, decline_reason, decision_date)
        VALUES (@ApplicationID, 'DECLINED',
                'LTV of ' + CAST(@LTV AS VARCHAR) + '% exceeds Tier D maximum of 120%',
                GETDATE());

        SELECT 'DECLINED' AS Decision,
               'Tier D LTV cap exceeded: ' + CAST(@LTV AS VARCHAR) + '% > 120% maximum' AS Reason;
        RETURN;
    END

    IF @CreditTier = 'E' AND @LTV > 100.00
    BEGIN
        INSERT INTO dbo.decision_log (application_id, decision, decline_reason, decision_date)
        VALUES (@ApplicationID, 'DECLINED',
                'LTV of ' + CAST(@LTV AS VARCHAR) + '% exceeds Tier E maximum of 100%',
                GETDATE());

        SELECT 'DECLINED' AS Decision,
               'Tier E LTV cap exceeded: ' + CAST(@LTV AS VARCHAR) + '% > 100% maximum' AS Reason;
        RETURN;
    END

    -- Determine LTV band for pricing lookup
    IF @LTV < 80
        SET @LTVBand = '<80';
    ELSE IF @LTV < 90
        SET @LTVBand = '80-90';
    ELSE IF @LTV < 100
        SET @LTVBand = '90-100';
    ELSE IF @LTV < 120
        SET @LTVBand = '100-120';
    ELSE
        SET @LTVBand = '120+';

    -- ────────────────────────────────────────────────────────────────────
    -- Step 7: Pricing Lookup
    -- ────────────────────────────────────────────────────────────────────
    SELECT @BaseRate = base_rate
    FROM dbo.pricing_matrix
    WHERE tier = @CreditTier
    AND term_months = @TermMonths
    AND ltv_band = @LTVBand;

    IF @BaseRate IS NULL
    BEGIN
        SET @Decision = 'REFERRED';
        INSERT INTO dbo.decision_log (application_id, decision, decline_reason, decision_date)
        VALUES (@ApplicationID, 'REFERRED', 'No pricing available for combination', GETDATE());

        SELECT 'REFERRED' AS Decision, 'No pricing matrix entry found' AS Reason;
        RETURN;
    END

    -- Dealer markup
    SELECT @DealerTier = dealer_tier, @DealerMarkupBPS = max_markup_bps
    FROM dbo.dealers
    WHERE dealer_id = @DealerID;

    SET @DealerMarkupBPS = ISNULL(@DealerMarkupBPS, 200);
    IF @DealerMarkupBPS > 200
        SET @DealerMarkupBPS = 200;  -- Cap at 200 bps

    SET @FinalRate = @BaseRate + (@DealerMarkupBPS / 100.0);

    -- ────────────────────────────────────────────────────────────────────
    -- Step 8: Calculate Monthly Payment
    -- ────────────────────────────────────────────────────────────────────
    DECLARE @MonthlyRate DECIMAL(10,8);
    SET @MonthlyRate = @FinalRate / 100.0 / 12.0;

    SET @MonthlyPayment = @LoanAmountRequested *
        (@MonthlyRate * POWER(1 + @MonthlyRate, @TermMonths)) /
        (POWER(1 + @MonthlyRate, @TermMonths) - 1);

    SET @MonthlyPayment = ROUND(@MonthlyPayment, 2);

    -- ────────────────────────────────────────────────────────────────────
    -- Step 9: Final Decision
    -- ────────────────────────────────────────────────────────────────────
    IF @DTIRatio > 0.65
        SET @Decision = 'DECLINED';
    ELSE IF @FICOScore < 520
        SET @Decision = 'DECLINED';
    ELSE IF @DerogatoryMarks > 3 OR @DTIRatio > 0.50 OR @LTV > 120
        SET @Decision = 'CONDITIONAL';
    ELSE
        SET @Decision = 'APPROVED';

    -- ────────────────────────────────────────────────────────────────────
    -- Step 10: Log Decision and Return Result
    -- ────────────────────────────────────────────────────────────────────
    INSERT INTO dbo.decision_log (
        application_id, applicant_id, fico_score, dti_ratio, ltv,
        credit_tier, base_rate, final_rate, monthly_payment,
        decision, decision_date
    )
    VALUES (
        @ApplicationID, @ApplicantID, @FICOScore, @DTIRatio, @LTV,
        @CreditTier, @BaseRate, @FinalRate, @MonthlyPayment,
        @Decision, GETDATE()
    );

    SELECT @Decision AS Decision,
           @CreditTier AS CreditTier,
           @FICOScore AS FICOScore,
           @DTIRatio AS DTIRatio,
           @LTV AS LTV,
           @BaseRate AS BaseRate,
           @FinalRate AS FinalRate,
           @MonthlyPayment AS MonthlyPayment,
           @TermMonths AS TermMonths;

END
GO
