"""Find formulas between the columns of a table and give their predictions to a context mixer as side information.

layout       delimiter, fields, and a column-by-column layout for xz
formulas     the formula search; cells replaced by ranks ("FS1" streams)
recurrences  the same search with the row above ("FR1" streams)
mixer        runs CM3, our context mixer (../cm3)
hints        predictions as side information ("HN1" archives): the method of the paper
hillshade    one formula written by hand, for comparison
"""
