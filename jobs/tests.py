from django.test import SimpleTestCase

from jobs.classify import classify, clearance_status, min_years_required


class MinYearsTests(SimpleTestCase):
    def test_plus_form(self):
        self.assertEqual(min_years_required("Requires 3+ years of experience with Java."), 3)

    def test_range_uses_lower_bound(self):
        self.assertEqual(min_years_required("0-2 years of professional experience"), 0)

    def test_word_numbers(self):
        self.assertEqual(min_years_required("At least five years experience in SQL."), 5)

    def test_largest_minimum_wins(self):
        text = "1 year of experience with Git. 4+ years of experience building APIs."
        self.assertEqual(min_years_required(text), 4)

    def test_in_lieu_of_degree_is_ignored(self):
        text = "Bachelor's degree or 4 years of equivalent experience in lieu of a degree."
        self.assertIsNone(min_years_required(text))

    def test_years_not_about_experience_are_ignored(self):
        self.assertIsNone(min_years_required("Founded 25 years ago. 401k match after 1 year."))


class ClearanceTests(SimpleTestCase):
    def test_active_clearance(self):
        self.assertEqual(clearance_status("Must possess an active Secret clearance."), "active")

    def test_ts_sci(self):
        self.assertEqual(clearance_status("TS/SCI with polygraph"), "active")

    def test_obtainable(self):
        self.assertEqual(clearance_status("Must have the ability to obtain a Secret clearance."), "obtainable")

    def test_none(self):
        self.assertEqual(clearance_status("Great benefits and a hybrid schedule."), "")


class ClassifyTests(SimpleTestCase):
    def test_new_grad_swe_in_richmond_scores_high(self):
        result = classify(
            "Associate Software Engineer - 2027 New Grad",
            "Hybrid. Build REST APIs in Python and Java with SQL and Git.",
            "Richmond, Virginia",
        )
        self.assertEqual(result["exclude_reason"], "")
        self.assertTrue(result["is_entry_level"])
        self.assertGreaterEqual(result["fit_score"], 90)
        self.assertIn("Python", result["skills_matched"])

    def test_java_does_not_match_javascript(self):
        result = classify("Web Developer", "JavaScript and React on site.", "Arlington, VA")
        self.assertNotIn("Java", result["skills_matched"])
        self.assertIn("JavaScript", result["skills_matched"])
        self.assertIn("React", result["skills_missing"])

    def test_senior_title_is_excluded(self):
        self.assertEqual(classify("Senior Data Analyst")["exclude_reason"], "senior title")

    def test_level_three_is_excluded(self):
        self.assertEqual(classify("Software Engineer III")["exclude_reason"], "senior title")

    def test_level_one_counts_as_entry_level(self):
        self.assertTrue(classify("Software Engineer I")["is_entry_level"])

    def test_years_over_limit_is_excluded(self):
        result = classify("Data Analyst", "Requires 5+ years of experience with SQL. On-site.")
        self.assertEqual(result["exclude_reason"], "needs 5+ yrs")

    def test_security_role_is_excluded(self):
        self.assertEqual(classify("Cybersecurity Analyst")["exclude_reason"], "security role")

    def test_clearance_in_title_is_not_a_security_role(self):
        result = classify("Software Engineer (Security Clearance)",
                          "Ability to obtain a security clearance. On-site.")
        self.assertEqual(result["role_type"], "software_engineer")
        self.assertTrue(result["clearance_obtainable"])
        self.assertEqual(result["exclude_reason"], "")

    def test_devops_is_excluded(self):
        self.assertEqual(classify("DevOps Engineer")["exclude_reason"], "infrastructure role")

    def test_remote_only_is_excluded(self):
        result = classify("Data Analyst", "This is a fully remote position.")
        self.assertEqual(result["exclude_reason"], "remote only")

    def test_hybrid_is_not_remote_only(self):
        result = classify("Data Analyst", "Remote two days a week, hybrid in Reston.")
        self.assertFalse(result["is_remote_only"])

    def test_off_target_title_scores_lower(self):
        on = classify("Business Analyst", "SQL and Tableau.", "Richmond, VA")["fit_score"]
        off = classify("Store Associate", "SQL and Tableau.", "Richmond, VA")["fit_score"]
        self.assertGreater(on, off)


class FilterAndRankTests(SimpleTestCase):
    def test_cleared_in_title_needs_active_clearance(self):
        result = classify("Cleared Junior Pega Application Developer - Hybrid")
        self.assertEqual(result["exclude_reason"], "active clearance")

    def test_hr_analyst_is_excluded(self):
        self.assertEqual(classify("HR Operations Analyst I")["exclude_reason"], "non_tech role")

    def test_financial_analyst_is_excluded(self):
        self.assertEqual(classify("Financial Reporting Analyst")["exclude_reason"], "non_tech role")

    def test_salesforce_is_not_sales(self):
        self.assertNotEqual(classify("Salesforce Developer")["role_type"], "non_tech")

    def test_junior_role_outranks_keyword_heavy_post_with_no_level(self):
        junior = classify("Junior Java Developer", "Java. Hybrid.", "Richmond, VA")["fit_score"]
        vendor = classify("Java Developer", "Java, SQL, JavaScript, HTML, CSS, REST APIs. On-site.",
                          "Richmond, VA")["fit_score"]
        self.assertGreater(junior, vendor)


class DuplicateKeyTests(SimpleTestCase):
    def test_same_job_in_two_cities_matches(self):
        from jobs.dedupe import duplicate_key
        self.assertEqual(duplicate_key("Leidos", "Junior Python Developer"),
                         duplicate_key("LEIDOS", "Junior Python Developer "))

    def test_req_ids_and_city_notes_are_ignored(self):
        from jobs.dedupe import duplicate_key
        self.assertEqual(duplicate_key("Accenture", "Junior Data Analyst (Crystal City, VA)"),
                         duplicate_key("Accenture", "Junior Data Analyst"))
        self.assertEqual(duplicate_key("AgileEngine", "Junior Java Developer ID101083"),
                         duplicate_key("AgileEngine", "Junior Java Developer"))

    def test_different_jobs_stay_apart(self):
        from jobs.dedupe import duplicate_key
        self.assertNotEqual(duplicate_key("TSC", "Software Engineer I"),
                            duplicate_key("TSC", "Junior Software Engineer (UAS)"))


SAMPLE_JSEARCH = {
    "job_id": "abc123==",
    "employer_name": "Brillient Corporation",
    "job_title": "Software Engineer/AI Developer",
    "job_description": "Entry level. Python, REST APIs and Git. Hybrid in Reston.",
    "job_apply_link": "https://example.com/apply",
    "job_publisher": "LinkedIn",
    "job_is_remote": False,
    "job_city": "Reston",
    "job_state": "VA",
    "job_posted_at_timestamp": 1765900000,
    "job_min_salary": 90000.0,
    "job_max_salary": 120000.0,
    "job_salary_period": "YEAR",
    "job_required_experience": {"no_experience_required": False, "required_experience_in_months": 36},
}


class JSearchTests(SimpleTestCase):
    def test_parse_result(self):
        from jobs.jsearch import parse_result
        fields = parse_result(SAMPLE_JSEARCH)
        self.assertEqual(fields["location"], "Reston, VA")
        self.assertEqual(fields["publisher"], "LinkedIn")
        self.assertEqual(fields["salary_min"], 90000)
        self.assertEqual(fields["hint_min_years"], 3)
        self.assertIsNotNone(fields["posted_at"])

    def test_hourly_pay_is_not_stored_as_salary(self):
        from jobs.jsearch import parse_result
        fields = parse_result({**SAMPLE_JSEARCH, "job_salary_period": "HOUR", "job_min_salary": 30.0})
        self.assertIsNone(fields["salary_min"])

    def test_missing_experience_block(self):
        from jobs.jsearch import parse_result
        fields = parse_result({**SAMPLE_JSEARCH, "job_required_experience": None, "job_is_remote": True})
        self.assertIsNone(fields["hint_min_years"])
        self.assertEqual(fields["location"], "Remote")

    def test_years_hint_used_when_text_has_none(self):
        result = classify("Data Analyst", "SQL and Tableau. On-site.", "Richmond, VA", min_years_hint=4)
        self.assertEqual(result["exclude_reason"], "needs 4+ yrs")

    def test_text_wins_over_hint(self):
        result = classify("Data Analyst", "1 year of experience with SQL. On-site.", "Richmond, VA", min_years_hint=4)
        self.assertEqual(result["min_years"], 1)

    def test_entry_level_hint(self):
        self.assertTrue(classify("Data Analyst", "SQL. On-site.", entry_level_hint=True)["is_entry_level"])
