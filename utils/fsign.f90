REAL FUNCTION FSIGN(A, B)
    REAL A, B, MAG
    MAG = FABS(A)
    IF (B .LT. 0.0) THEN
        FSIGN = MAG * (-1.0)
    ELSE
        FSIGN = MAG
    ENDIF
    RETURN
END
