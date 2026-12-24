"""The project goes on: 20 more areas, 10 things each. r rule, d decision, f fact, x failed. Written before any reader ran."""
TEXT='''
parking
r The car park closes its barrier 25 minutes before the last boat.
r Parking is free for the first 40 minutes, then 18 kroner for every started hour.
r Caravans pay for two places in the car park.
f The barrier counts motorbikes twice. Take one off for every number plate that starts with MC.
r A lost parking ticket costs 260 kroner, whatever the time.
d Parking days start at 04:00, so that the night boat doesn't cost two days.
r Islanders with a green card park free from October to April only.
f The parking machine sends its times in winter time all year.
r Parking fines are never sent to an address abroad.
x Tried to read number plates from the camera at the quay. Salt on the lens made it useless.
kiosk
r The kiosk orders bread before 13:30, later orders are for the day after.
r Ice cream is not sold below 5 degrees, the machine is off then.
f The kiosk's scale rounds to 5 grams.
r Newspapers that are left go back on Thursdays.
r Tobacco is counted every evening, by two people, both names are kept.
d Kiosk prices end in 0 or 5, always rounded up.
f The kiosk's card reader reports Swedish cards as foreign, there is no fee for them.
r A receipt of more than 1000 kroner needs the name of the buyer.
r Gift cards from the kiosk are valid for 3 years.
x Tried self-service in the kiosk. We lost a tenth of the goods in a week.
lostfound
r Found things are kept for 90 days, phones and wallets for 180.
r Wet clothes are thrown away after 3 days.
r The description of a found wallet never says how much money was in it.
d Found things get a number with the year in front, like 25-0412.
f The police only take the list as one page, 38 lines.
r Keys go to the police after 14 days.
r Whoever collects something shows an identity card, and we note only the last four digits.
f The shelf on Alken is emptied on Mondays, the one on Lomvi on Fridays.
r Medicine is handed in the same day.
x Tried to put pictures of found things on the website. People claimed things that weren't theirs.
groups
r A group is 10 passengers or more, school classes from 8.
r Groups get 12 percent off, schools 35.
r For every 15 pupils one teacher travels free.
r A group can change its number until 5 days before, after that it pays for the number it gave.
d Groups are seated in the aft lounge.
f The travel agencies call a group a party in their files.
r Groups pay within 21 days after the trip.
r No groups on the 07:10 boat, it is full of commuters.
r A group that doesn't come pays half.
x Tried to split groups over two boats automatically. Teachers refused.
invoices
r Invoices go out on the 3rd, for the month before.
r The invoice number starts at 1 every year, with the year in front.
r A reminder is sent after 16 days, the second after 30, then it goes to the office.
r The reminder fee is 35 kroner, and the first reminder is free.
f The bank's file has the customer's reference in columns 61 to 72.
d Payments are matched to the oldest open invoice first.
r Differences under 2 kroner are written off.
r Municipalities get their invoices as electronic invoices only.
f The accounting program refuses names longer than 34 characters.
x Tried to match payments by amount. Too many tickets cost the same.
timetable
r The summer timetable starts on the last Saturday of April.
r On Christmas Eve the last boat leaves at 14:00.
r Changes to the timetable are published 28 days ahead.
d Times in the timetable are the time the boat leaves, never when it arrives.
f The county's file calls Sundays day 0.
r A trip that is only for school days has an S behind the time.
r On Ascension Day the boats run like on Sundays.
r Two boats never leave from the same quay within 12 minutes.
f The printed timetable has room for 26 trips per page.
x Tried to make the timetable from last year's delays. It drifted by minutes every week.
weather
r Boats stop at a wave height of 2.8 metres, Lomvi at 2.2.
r The wind counts as the mean of 10 minutes, not the gusts.
f The buoy at Skarv reports in feet.
f The weather service allows 20 calls an hour.
r A forecast older than 3 hours is not used.
d The captain decides, the program only warns.
r In fog under 300 metres of sight the speed is limited to 9 knots.
r Ice warnings go out below minus 6 degrees.
f The sensor on the pier shows 1.5 degrees too much in sunshine.
x Tried to foresee cancellations a week ahead. No better than a coin.
training
r Fire drills are held every 14 days, with a new crew before the first trip.
r A certificate is renewed 60 days before it runs out.
r First aid courses count for 2 years.
d Drills are entered by the mate, not by the captain.
f The maritime office uses codes, D7 is a fire drill and D9 man overboard.
r A new deckhand works 5 trips with a mentor.
r Training time is paid as working time.
f The course centre's list has the dates as week numbers.
r The drill report names who was missing.
x Tried online drills. The maritime office doesn't accept them.
stock
r An order for spare parts over 8000 kroner needs two signatures.
r At least 2 fuel filters are always in stock for each vessel.
f The supplier's part numbers have a check digit at the end, leave it out when comparing.
r Paint is not stored on board.
d Stock is counted in the first week of January.
r Parts for Ternen are marked with a blue dot.
f The supplier closes in week 29 and 30.
r Batteries older than 4 years are replaced, whatever they measure.
r Returned parts go into quarantine for 7 days.
x Tried barcodes on small parts. They came off in oil.
survey
r The customer survey is sent 2 days after a trip, never twice in 6 months.
r Answers are kept without the name.
r A mark of 3 or less is read by a person.
f The survey tool turns the scale round, 1 is best there.
d Surveys are counted by trip, not by customer.
r No survey after a cancelled trip.
r Results with fewer than 12 answers are not published.
f Half of the answers come within 5 hours.
r Children are never asked.
x Tried a survey on paper on board. Nobody typed them in.
harbourfees
r The harbour fee is 1.15 kroner per gross ton and call.
r A call of less than 30 minutes counts as half.
f Lomvi was measured again, it is 412 gross tons now.
r Harbour fees are paid every quarter, on the 20th.
d A call belongs to the day the boat arrives.
r On national holidays the harbour fee is the double.
f The harbour's list uses the call signs, not the names.
r Waiting outside the harbour costs nothing.
r Complaints about a fee are made within 8 days.
x Tried to count calls from the position signal. It jumps between two quays.
bikes
r Bicycles cost 30 kroner, electric ones 45.
r At most 14 bicycles per trip, 6 on Lomvi.
r Children's bicycles under 20 inches are free.
r Bicycles are taken on board last.
d Bicycle trailers count as a bicycle.
f The bicycle deck on Alken floods above 1.9 metres of waves, no bicycles then.
r Tandems pay for two.
r Bicycles can't be booked, only bought on the quay.
f Rental bicycles have numbers from 700.
x Tried bicycle stands on the front deck. They rusted in one winter.
phones
r The phone is answered from 06:30 to 20:00, on Sundays from 09:00.
r Calls are never recorded.
r After 4 minutes of waiting people are offered a call back.
f The phone system counts a call back as a new call.
d The office gets calls in German, the quay all others.
r Lost calls are called back the same day.
f Internal numbers have 3 digits and start with 4.
r Complaints on the phone get a number, starting with K.
r The answering machine never names a person.
x Tried a voice menu. Most people hung up at the second question.
charter
r A charter is at least 3 hours.
r The price for a charter is 5200 kroner an hour, after 23:00 it is 6900.
r For a charter 30 percent is paid in advance.
r A charter needs one crew member more than a normal trip.
d Charters are planned after the normal trips, never instead of one.
f The bar on a charter needs a permit, the municipality takes 15 days.
r Music stops at 01:00 on a charter.
r Charters are cancelled free of charge until 21 days before.
r Fireworks are never allowed.
x Tried charter prices by the number of guests. Everybody gave a low number.
safety
r One life raft place more than there are people, always.
r Passengers are counted twice before leaving, by two people.
r The safety talk is given in Norwegian and English, in July also in German.
f The counter at the gangway misses children under 90 centimetres.
d Near accidents are reported without names.
r A report on an accident goes to the maritime office within 72 hours.
r Gas bottles over 11 kilos don't come on board.
r The emergency light is tested on the 1st of each month.
f The smoke sensor in the galley is reset by hand.
x Tried to count people with the camera. Umbrellas.
schoolcards
r School cards are valid from 05:30 to 17:30 on school days.
r A lost school card costs 85 kroner, the second one 170.
r School cards run out on the 20th of June.
f The school office sends the birthdays without the century.
d A pupil with two homes gets two cards.
r School cards don't give points.
r Pupils over 20 need a paper from the school.
f The card printer cuts names after 22 letters.
r A school card is never valid on the night boat.
x Tried school cards on the phone. Batteries were empty in the afternoon.
energy
r Shore power is used when a boat lies for more than 50 minutes.
f The shore power meter on quay C counts 40 times too little.
r The electric ferry charges to 85 percent, only on Fridays to 100.
r Power is bought by the hour, the price of the day before counts.
d The savings are counted against the year 2019.
r Charging stops when the harbour uses more than 630 kilowatts.
f The charger speaks in tenths of an ampere.
r Heating on board is off from May to September.
r The energy report is due on the 15th of February.
x Tried solar cells on the terminal roof. The gulls broke them.
cleaning
r The boats are washed every night, with salt on deck twice a week.
r Cleaning is noted with the time it was finished.
d The cleaning company is paid by the trip, not by the hour.
r No bleach on Ternen, the deck is aluminium.
r Toilets are checked every 2 hours in summer, every 4 in winter.
f The cleaning company calls Alken boat 2 and Lomvi boat 1.
r A dog's place is cleaned after every trip.
r The windows are washed on Wednesdays.
f The water on quay D is switched off from November to March.
x Tried cleaning during the day. The passengers complained about the smell.
tours
r The seal tour needs at least 11 guests, otherwise they are moved to the next day.
r Seal tours go from the 5th of May to the 28th of September.
r The guide gets 9 percent of the tour sales.
r A tour ticket is not valid on normal boats.
d Tours that see no seal give a voucher for half the price.
f The guide's tablet is on Danish settings, it writes a comma for the point.
r Under 4 years a tour is free.
r Binoculars cost 25 kroner and a deposit of 200.
r Tours keep 50 metres away from the seals.
x Tried tours in the evening. The seals are gone after 18:00.
archive
r Passenger lists are deleted after 30 days, the numbers are kept.
r Ship's logs are kept for 10 years.
r Pictures from the cameras are deleted after 72 hours.
d The archive is written once and never changed, a correction is a new file.
f The archive's clock is 7 minutes slow.
r Files in the archive are named by day first, then by vessel.
r Pay slips are only opened by the office manager.
f The old tapes from before 2011 can only be read by the museum.
r Backups are tested on the first Tuesday of a quarter.
x Tried to pack the archive tighter. Reading one day took an hour.
'''
KIND=dict(r='rule',d='decision',f='fact',x='failed');ITEMS2=[];AREAS2=[]
for line in TEXT.strip().split('\n'):
    if ' ' not in line: AREAS2.append(line)
    else: ITEMS2.append((AREAS2[-1],KIND[line[0]],line[2:]))
