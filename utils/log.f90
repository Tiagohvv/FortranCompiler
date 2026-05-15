REAL FUNCTION LOG(X)
    REAL X, Y, E
    INTEGER I
    IF (X .LE. 0.0) THEN
        LOG = -1E30 ! Representação de erro
    ELSE
        Y = 0.0 ! Estimativa inicial
        DO I = 1, 10
            E = EXP(Y)
            Y = Y + 2.0 * (X - E) / (X + E)
        END DO
        LOG = Y
    ENDIF
    RETURN
END
