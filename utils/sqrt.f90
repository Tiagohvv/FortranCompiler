REAL FUNCTION SQRT(X)
    REAL X, L1, L2
    IF (X .LT. 0.0) THEN
        SQRT = 0.0
    ELSE IF (X .EQ. 0.0) THEN
        SQRT = 0.0
    ELSE
        L1 = X / 2.0
        L2 = X / L1
        DO WHILE (FABS(L1 - L2) > 1E-6)
            L1 = (L1 + L2) / 2.0
            L2 = X / L1
        END DO
        SQRT = L1
    ENDIF
    RETURN
END
