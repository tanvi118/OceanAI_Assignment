REGISTRY={'csv_lookup':{'purpose':'Query supplied CSV records'},'calculator':{'purpose':'Safe arithmetic'},'current_date':{'purpose':'Current date'},'weather':{'purpose':'Open-Meteo weather'}}
def select(brief):
 b=brief.lower(); t=[]; w={}
 if any(x in b for x in ['csv','catalog','catalogue','part number','spare part']): t.append('csv_lookup'); w['csv_lookup']='Structured catalogue lookup requested.'
 if any(x in b for x in ['calculate','calculation','total','quantity','price','cost']): t.append('calculator'); w['calculator']='Arithmetic requested.'
 if any(x in b for x in ['current date','today']): t.append('current_date'); w['current_date']='Current-date reasoning requested.'
 if 'weather' in b: t.append('weather'); w['weather']='Weather requested.'
 return t,w
