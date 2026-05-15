REAL FUNCTION TAN(X)
    REAL X, S, C
    S = SIN(X)
    C = COS(X)
    IF (C .EQ. 0.0) THEN
        TAN = 0.0
    ELSE
        TAN = S / C
    ENDIF
    RETURN
END
