import io
import unittest
from openpyxl import Workbook
from data_pipeline import ValidationError
from weekly_import import review_weekly_workbook

ROSTER = [{'Student Number':'001','Student Name':'Alpha, Demo','Group':'G7A'}, {'Student Number':'002','Student Name':'Beta, Other','Group':'G7A'}]


def workbook(pending='Demo', low='Other', code='2627-Exact - Code'):
    book=Workbook();sheet=book.active;sheet.title='Week 12'
    sheet.append(['Weekly report'])
    sheet.append(['Math',None,None,None,None,None,None,'Teacher Follow-Up'])
    sheet.append(['Teacher','Grade','Quiz #','# of students','# completed','completion','average score','No Attempts','Low Scores'])
    sheet.append(['Demo Teacher','G7',code,2,1,.5,80,pending,low])
    scratch=book.create_sheet('Hoja1');scratch.append(['Ignored non-weekly data'])
    out=io.BytesIO();book.save(out);return out.getvalue()


class WeeklyImportTests(unittest.TestCase):
    def test_exact_identity_scores_and_code(self):
        review=review_weekly_workbook(workbook('Demo (0%)','Other 64%','  2627-Literal-Code  '),ROSTER)
        self.assertFalse(review.issues)
        self.assertEqual([(r['number'],r['status']) for r in review.records],[('001','Pending'),('002','Low Score')])
        self.assertEqual(review.records[0]['code'],'  2627-Literal-Code  ')
        self.assertEqual(review.records[0]['week'],'Week 12')
        self.assertEqual(review.ignored_sheets,['Hoja1'])

    def test_ambiguity_requires_explicit_alias(self):
        roster=ROSTER+[{'Student Number':'003','Student Name':'Gamma, Demo','Group':'G7A'}]
        review=review_weekly_workbook(workbook(),roster)
        with self.assertRaises(ValidationError):review.require_valid()
        aliases=[{'Grade':'G7','Subject':'Math','Report Name':'Demo','Student Number':'003'}]
        review=review_weekly_workbook(workbook(),roster,aliases)
        self.assertFalse(review.issues)
        self.assertEqual(review.records[0]['number'],'003')

    def test_missing_identity_conflicts_formulas_and_empty_import(self):
        for content in [workbook('Unknown'),workbook('Demo','Demo'),workbook('=A1'),workbook('Demo',None,None)]:
            with self.assertRaises(ValidationError):review_weekly_workbook(content,ROSTER).require_valid()

    def test_all_current_requires_actual_quizzes(self):
        review=review_weekly_workbook(workbook(None,None),ROSTER)
        self.assertEqual(review.require_valid(),[])
        self.assertEqual(review.quiz_rows,1)

    def test_scores_and_parentheses_separate_people_without_numeric_students(self):
        for text in ['Demo 69.4% Other 40.6%', 'Demo (0%) Other (0%)', 'Demo 69,4% Other 40,6%', 'Demo. Other']:
            review=review_weekly_workbook(workbook(text,None),ROSTER)
            self.assertFalse(review.issues,text)
            self.assertEqual([r['number'] for r in review.records],['001','002'])

    def test_multiword_given_and_family_initials_are_unique_aliases(self):
        roster=[{'Student Number':'001','Student Name':'Alpha Beta, Demo Other','Group':'G7A'}]
        for label in ['Demo AB','Demo O']:
            review=review_weekly_workbook(workbook(label,None),roster)
            self.assertFalse(review.issues)
            self.assertEqual(review.records[0]['number'],'001')

    def test_full_name_word_order_is_allowed_only_if_unique(self):
        roster=[{'Student Number':'001','Student Name':'Alpha Beta Demo','Group':'G7A'}]
        review=review_weekly_workbook(workbook('Demo Alpha Beta',None),roster)
        self.assertFalse(review.issues)
        roster.append({'Student Number':'002','Student Name':'Beta Alpha Demo','Group':'G7A'})
        with self.assertRaises(ValidationError):review_weekly_workbook(workbook('Demo Alpha Beta',None),roster).require_valid()

    def test_typos_are_never_fuzzy_matched(self):
        with self.assertRaises(ValidationError):review_weekly_workbook(workbook('Dmmo',None),ROSTER).require_valid()

    def test_surname_prefixes_and_initials_in_either_order(self):
        roster=[{'Student Number':'001','Student Name':'Alpha, Demo','Group':'G7A'},
                {'Student Number':'002','Student Name':'Beta, Demo','Group':'G7A'}]
        for label,number in [('Demo Alp','001'),('Alp Demo','001'),('Demo A.','001'),
                             ('A. Demo','001'),('D. Alpha','001'),('Alpha D.','001'),
                             ('Demo Bet','002'),('Bet Demo','002'),('Demo Beta','002'),
                             ('Demo B. (42.5%)','002'),('Démo Álp.','001')]:
            with self.subTest(label=label):
                review=review_weekly_workbook(workbook(label,None),roster)
                self.assertFalse(review.issues)
                self.assertEqual(review.require_valid()[0]['number'],number)

    def test_prefix_collisions_and_bare_given_names_stay_in_review(self):
        roster=[{'Student Number':'001','Student Name':'Alpha, Demo','Group':'G7A'},
                {'Student Number':'002','Student Name':'Alpine, Demo','Group':'G7A'},
                {'Student Number':'003','Student Name':'Alpha, Different','Group':'G8'}]
        for label in ['Demo','Demo Alp','Alp Demo','Demo A.']:
            with self.subTest(label=label):
                review=review_weekly_workbook(workbook(label,None),roster)
                self.assertEqual(len(review.issues),1)
                self.assertEqual(review.issues[0]['Candidate Numbers'],'001, 002')
                self.assertEqual(review.publication_records(),[])
        self.assertFalse(review_weekly_workbook(workbook('Demo Alph',None),roster).issues)

    def test_prefixes_do_not_guess_typos_or_incomplete_given_names(self):
        roster=[{'Student Number':'001','Student Name':'Alpha, Demo','Group':'G7A'}]
        for label in ['Demo Al','Dem Alp','Demo Alh','Unknown Demo','D A']:
            with self.subTest(label=label):
                self.assertTrue(review_weekly_workbook(workbook(label,None),roster).issues)

    def test_bad_alias_cannot_assign_another_grade(self):
        alias=[{'Grade':'G8','Subject':'','Report Name':'Unknown','Student Number':'001'}]
        with self.assertRaises(ValidationError):review_weekly_workbook(workbook('Unknown'),ROSTER,alias)


if __name__=='__main__':unittest.main()
