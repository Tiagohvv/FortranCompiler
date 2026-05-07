program 
 integer grade

  print *, 'Enter grade value = '
  read *, grade

  if ( grade >= 90 ) then
     print *
     print *, 'A'
  else if ( grade >= 80 ) then
     print *
     print *, 'B'
  else if ( grade >= 70 ) then
     print *
     print *, 'C'
  else if ( grade >= 60 ) then
     print *
     print *, 'D'
  else
     print *
     print *, 'F'                
  end if
end  