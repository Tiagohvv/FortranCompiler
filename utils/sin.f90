REAL FUNCTION SIN(X)
    REAL X, TERM, SUM, X2
    INTEGER I
    SUM = X
    TERM = X
    X2 = X * X
    DO I = 1, 10
        TERM = -TERM * X2 / ((2 * I) * (2 * I + 1))
        SUM = SUM + TERM
    END DO
    SIN = SUM
    RETURN
END
