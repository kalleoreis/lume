import unittest
from app.finance import to_cents,brl
class T(unittest.TestCase):
 def test_parse(self): self.assertEqual(to_cents("1.234,56"),123456)
 def test_format(self): self.assertEqual(brl(1590000),"R$ 15.900,00")
 def test_negative(self):
  with self.assertRaises(ValueError): to_cents("-2,00")
if __name__=="__main__": unittest.main()
