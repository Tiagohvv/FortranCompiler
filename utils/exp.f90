REAL FUNCTION EXP(X)
    REAL X, TERM, SUM
    INTEGER I
    SUM = 1.0
    TERM = 1.0
    DO I = 1, 15
        TERM = TERM * X / I
        SUM = SUM + TERM
    END DO
    EXP = SUM
    RETURN
END
