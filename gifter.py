# gifter.py
#
# reads a text file of participants and builds a random gift assignment
# (a permutation) with these constraints:
#   - nobody gives to themself
#   - no reciprocal pairs (A->B and B->A)
#   - nobody gives to someone in their own household
#   - nobody gives to who they gave to last year or two years ago
# dry run: outputs a summary plus the text of each person's email
# with -send: emails each person their assignment from your Gmail
#
# input file format (whitespace separated, one participant per line,
# '#' starts a comment line):
#   <name> <email> <household> ... <2 years ago> <last year>
#
# usage:
#        > python gifter.py <options-list>
#
# example:
#   > python gifter.py -seed 20141123 -inFname usbank2014.in -outFname usbank2014.out
#
# options:
#
#  -seed       <int>     seed for random number generator
#  -inFname    <str>     input file
#  -outFname   <str>     output text file
#  -optsFname  <str>     file for input options
#  -amount     <int>     approximate gift value in dollars (default 100)
#  -version    <str>     version shown in the email signature (default 0.2026)
#  -subject    <str>     email subject (default "Xmas Gift Exchange")
#  -send                 email everyone through Gmail without showing the
#                        pairings; without it the script is a dry run that
#                        prints the pairings and writes the emails to outFname
#  -clientSecret <str>   Google OAuth client file (default client_secret.json)
#
# sending setup: see mailer.py
#

import html
import random
import sys

import sb


# initialize class to read options
options = sb.oneliner()
options.helpmsg = ('usage: \n       > python gifter.py <options-list>\n'+
    'example:'+
    '\noptions:\n')
options.addopt('seed',                   -1,'seed for random number generator','int')
options.addopt('inFname',      'infileKid.in','input participants file','str')
options.addopt('outFname',    'outfileKid.out','output summary/email file','str')
options.addopt('optsFname',            None,'options file','str')
options.addopt('amount',                100,'approximate gift value in dollars','int')
options.addopt('version',          '0.2026','version shown in the email signature','str')
options.addopt('subject','Xmas Gift Exchange','email subject line','str')
options.addopt('send',                 False,'actually email everyone (otherwise a dry run)','bool')
options.addopt('clientSecret','client_secret.json','Google OAuth client file for sending','str')

# read in commandline to get options filename, help
options.parsecmd(sys.argv)

# if help is specified, do the help message
if options.getopt('help'):
  options.printopts()
  sys.exit(0)

# overide default options from file
if options.getopt('optsFname') != None:
  options.parsefile(options.opts['optsFname'][1])

# re-read the commandline to override filename options
options.parsecmd(sys.argv)

# TODO incorporate many of the following standard functionalities into oneliner class
# TODO handle deprecated options in oneliner class

# import options to local variable names
seed       = options.getopt('seed')
inFname    = options.getopt('inFname')
outFname   = options.getopt('outFname')
optsFname  = options.getopt('optsFname')
amount     = options.getopt('amount')
version    = options.getopt('version')
subject    = options.getopt('subject')
send       = options.getopt('send') in (True, 'True', 'true', '1', 'yes')
clientSecret = options.getopt('clientSecret')

if seed == -1:
   print('seed is set to -1, or no seed given')
else:
   random.seed(seed)



bar = '\n\n###########################################################################\n\n'

# read participants from file, skipping blank lines and '#' comments
# columns: <name> <email> <household> ... <2 years ago> <last year>
people = []
with open(inFname, 'r') as f:
    for line in f:
        fields = line.split()
        if fields and not fields[0].startswith('#'):
            people.append(fields)
k = len(people)

def violation(giver, recv):
    """Return the reason giver->recv breaks a rule, or None if it is allowed."""
    g, r = people[giver], people[recv]
    if giver == recv:
        return 'giving to themself'
    if receiver[recv] == giver:
        return 'giving to their giver'
    if r[2] == g[2]:
        return 'giving within household'
    if r[0] == g[-1]:
        return 'same as last year'
    if r[0] == g[-2]:
        return 'same as 2 years ago'
    return None

# randomly shuffle assignments until every rule is satisfied
maxTries = 100000
rejections = {}
for count in range(1, maxTries + 1):
    order = list(range(k))
    random.shuffle(order)
    receiver = dict(enumerate(order))
    reasons = [violation(i, receiver[i]) for i in range(k)]
    reasons = [x for x in reasons if x]
    if not reasons:
        break
    rejections[reasons[0]] = rejections.get(reasons[0], 0) + 1
else:
    print('Too many attempts ({}); rejections: {}'.format(maxTries, rejections))
    sys.exit(1)
print('Found a valid assignment on attempt {} (rejections: {})'.format(count, rejections))


# compose each person's email
emails = []
for i in range(k):
    giver, recv = people[i][0], people[receiver[i]][0]
    text = ('Dear {g},\n\n'
            'You are invited to participate in the Xmas Gift Exchange. '
            'Your assignment is to give a gift to {r} with an approximate value of ${a}.\n\n'
            'Sincerely,\n'
            'The Gift-Exchange-O-Matic, version {v}\n').format(g=giver, r=recv, a=amount, v=version)
    html_body = ('Dear {g},<br><br>'
                 'You are invited to participate in the Xmas Gift Exchange. '
                 'Your assignment is to give a gift to <strong>{r}</strong> '
                 'with an approximate value of ${a}.<br><br>'
                 'Sincerely,<br>'
                 'The Gift-Exchange-O-Matic, version {v}').format(
                     g=html.escape(giver), r=html.escape(recv), a=amount, v=html.escape(version))
    emails.append((giver, people[i][1], text, html_body))


if not send:
    # dry run: show everything on screen and in the output file
    with open(outFname, 'w') as f2:
        print('Summary:')
        f2.write('\nSummary:\n\n')
        for i in range(k):
            line = people[i][0].ljust(15) + ' gives a gift to     ' + people[receiver[i]][0]
            print(line)
            f2.write(line + '\n')
        for giver, to, text, _ in emails:
            f2.write(bar)
            f2.write('To: ' + to + '\nSubject: ' + subject + '\n\n' + text)
    print('\nDry run only; nothing was sent. Add -send to email everyone.')
    sys.exit(0)


# send mode: never print or save who has whom; Gmail's Sent folder is the record
import mailer

print('\nAbout to email {} people (subject "{}", ${}):'.format(k, subject, amount))
for giver, to, _, _ in emails:
    print('  ' + giver.ljust(15) + to)
if input('Type "send" to send them: ').strip().lower() != 'send':
    print('Cancelled; nothing was sent.')
    sys.exit(0)

service = mailer.get_service(clientSecret)
for n, (giver, to, text, html_body) in enumerate(emails):
    try:
        mailer.send(service, mailer.build_message(to, subject, text, html_body))
    except Exception as e:
        # some people already have their assignment, so a re-draw would be unfair;
        # save the unsent emails so they can be sent by hand
        unsent = outFname + '.unsent'
        with open(unsent, 'w') as f2:
            for g, t, body, _ in emails[n:]:
                f2.write(bar + 'To: ' + t + '\nSubject: ' + subject + '\n\n' + body)
        print('\nFAILED sending to {} ({}): {}'.format(giver, to, e))
        print('{} of {} emails were sent. Do NOT re-run the draw. The unsent emails '
              'are in {}; forward them without reading.'.format(n, k, unsent))
        sys.exit(1)
    print('  sent to ' + giver)
print('\nAll {} emails sent. Search your Gmail Sent folder for "{}" if you ever need the history.'.format(k, subject))
