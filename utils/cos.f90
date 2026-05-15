REAL FUNCTION COS(X)
    REAL X, TERM, SUM, X2
    INTEGER I
    SUM = 1.0
    TERM = 1.0
    X2 = X * X
    DO I = 1, 10
        TERM = -TERM * X2 / ((2 * I - 1) * (2 * I))
        SUM = SUM + TERM
    END DO
    COS = SUM
    RETURN
END
