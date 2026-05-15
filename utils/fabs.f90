REAL FUNCTION FABS(X)
    REAL X
    IF (X .LT. 0.0) THEN
        FABS = X * (-1.0)
    ELSE
        FABS = X
    ENDIF
    RETURN
END
