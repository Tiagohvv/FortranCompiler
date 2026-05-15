INTEGER FUNCTION ABS(N)
    INTEGER N
    IF (N .LT. 0) THEN
        ABS = -N
    ELSE
        ABS = N
    ENDIF
    RETURN
END
