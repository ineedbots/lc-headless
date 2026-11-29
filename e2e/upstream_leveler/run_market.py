"""Run the P7 paired supply case independently of the training scenarios."""
import sys
from run import SUITE, harness

MARKET = dict(SUITE, name='upstream-leveler-market', prefix='p7m',
              cases={'mk': 'Maker', 'by': 'Buyer'}, partners=[('mk', 'by')])

if __name__ == '__main__':
    sys.exit(harness.main(MARKET))
