import pytest

from atlas.discovery.detect import detect


@pytest.mark.parametrize("url,expected", [
 ("https://boards.greenhouse.io/stripe/jobs/123", "greenhouse:stripe"),
 ("https://job-boards.greenhouse.io/Airbnb/jobs/9?gh_src=x", "greenhouse:airbnb"),
 ("https://boards.greenhouse.io/embed/job_app?for=datadog&token=1", "greenhouse:datadog"),
 ("https://jobs.lever.co/palantir/abc-def", "lever:palantir"),
 ("https://jobs.ashbyhq.com/Ramp/uuid/application", "ashby:Ramp"),
 ("https://jobs.smartrecruiters.com/BoschGroup/7440", "smartrecruiters:BoschGroup"),
 ("https://apply.workable.com/huggingface/j/ABC/", "workable:huggingface"),
 ("https://bunq.recruitee.com/o/data-analyst", "recruitee:bunq"),
 ("https://statestreet.wd1.myworkdayjobs.com/en-US/Global/job/Boston/Analyst_R-1", "workday:statestreet|wd1|Global"),
 ("https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite/job/x", "workday:nvidia|wd5|NVIDIAExternalCareerSite"),
])
def test_detect(url, expected):
    assert detect(url).source_id == expected

@pytest.mark.parametrize("url", ["https://example.com/careers", "not a url", "https://boards.greenhouse.io/embed/job_app",
                                 "https://jobs.lever.co/", "https://www.recruitee.com/"])
def test_no_detect(url):
    assert detect(url) is None
