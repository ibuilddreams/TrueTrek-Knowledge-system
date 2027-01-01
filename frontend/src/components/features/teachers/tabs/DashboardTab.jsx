"use client";

import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Users, TrendingUp, AlertCircle, Sparkles, RefreshCw,
  GraduationCap, BookOpen, ClipboardList, CircleHelp, BookText,
  Clock3, MessageCircle, Plus, Video,
} from 'lucide-react';
import { motion } from 'motion/react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import { useTeacherDashboard } from '@/hooks/useTeacherDashboard';
import { requestAdvisorAdvice } from '@/services/advisorService';
import MarkdownMiniRenderer from '@/components/ui/MarkdownMiniRenderer';
import { useAuth } from '@/hooks/useAuth';
import { useTeacherApprovalState } from '@/hooks/useTeacherApprovalState';
import { AUTH_ROLES } from '@/constants/auth';
import PortalCard, { PortalStat } from '@/components/features/portal/shell/PortalCard';
import {
  PortalButton,
  PortalEmpty,
  PortalPill,
} from '@/components/features/portal/shell/PortalUI';
import { portalHref } from '@/components/features/portal/shell/portalNav';

// Seeded course titles open with their code ("CEO-101: The Athlete CEO..."),
// which is all that fits on a bar chart's axis — and is how the design labels
// these bars. A title without a code falls back to being wrapped.
function axisLabelFor(value) {
  const code = String(value).match(/^([A-Z]{2,4}-\d{3})\b/);
  return code ? code[1] : String(value);
}

function wrapAxisLabel(value, maxCharsPerLine = 16) {
  const words = String(value).split(" ");
  const lines = [""];
  for (const word of words) {
    const lineIndex = lines.length - 1;
    const candidate = lines[lineIndex] ? `${lines[lineIndex]} ${word}` : word;
    if (!lines[lineIndex] || candidate.length <= maxCharsPerLine) {
      lines[lineIndex] = candidate;
    } else if (lines.length < 2) {
      lines.push(word);
    } else {
      lines[lineIndex] = `${lines[lineIndex]}…`;
      break;
    }
  }
  return lines;
}

function truncateAxisLabel(value, maxChars) {
  const text = String(value);
  return text.length > maxChars ? `${text.slice(0, maxChars - 1)}\u2026` : text;
}

// Below this many pixels per bar there is not enough room to print a course
// code flat under each one, and the labels start overlapping each other.
const UPRIGHT_TICK_BAND_PX = 58;

// Roughly what the Y axis and the chart's own margins take off the card's
// width before any bar is drawn (a 60px axis against a -20px left margin).
const CHART_AXIS_GUTTER_PX = 44;

/**
 * Whether a chart this wide has to turn its labels to fit this many bars.
 *
 * This is measured rather than taken from a Tailwind breakpoint on purpose:
 * the two cards are one column on a phone and half a column from `lg` up, and
 * how many courses a teacher holds decides the rest, so the viewport's width
 * says very little about the space one label actually gets.
 */
function axisNeedsTurnedLabels(containerWidth, tickCount) {
  if (!containerWidth || !tickCount) return false;
  return (containerWidth - CHART_AXIS_GUTTER_PX) / tickCount < UPRIGHT_TICK_BAND_PX;
}

/**
 * The width of an element, watched, so the charts can lay their axis out
 * against the room they have. Returns 0 until the first measurement lands,
 * which reads as "plenty of room" — the upright labels these started as.
 */
function useMeasuredWidth() {
  const [width, setWidth] = useState(0);
  const observerRef = useRef(null);

  const ref = useCallback((node) => {
    if (observerRef.current) {
      observerRef.current.disconnect();
      observerRef.current = null;
    }
    if (!node) return;
    setWidth(node.getBoundingClientRect().width);
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (entry) setWidth(entry.contentRect.width);
    });
    observer.observe(node);
    observerRef.current = observer;
  }, []);

  useEffect(() => () => observerRef.current?.disconnect(), []);

  return [ref, width];
}

function CourseAxisTick({ x, y, payload, turned }) {
  const label = axisLabelFor(payload.value);

  if (turned) {
    return (
      <g transform={`translate(${x},${y})`}>
        <text
          x={0}
          y={0}
          dy={12}
          textAnchor="end"
          transform="rotate(-45)"
          fontSize={10}
          fill="#6b7280"
        >
          {truncateAxisLabel(label, 12)}
        </text>
      </g>
    );
  }

  const lines = wrapAxisLabel(label);
  return (
    <g transform={`translate(${x},${y})`}>
      {lines.map((line, index) => (
        <text
          key={index}
          x={0}
          y={0}
          dy={12 + index * 13}
          textAnchor="middle"
          fontSize={11}
          fill="#6b7280"
        >
          {line}
        </text>
      ))}
    </g>
  );
}

/**
 * What the dashboard is while an application is still with the review team.
 *
 * Every figure on this screen is built from the courses a teacher holds and
 * the students inside them, and an unapproved teacher has neither — the
 * server refuses course creation outright
 * (`teacher_onboarding.permissions.IsApprovedTeacher`). So the ordinary empty
 * state is not merely unhelpful here, it is wrong: "once students begin
 * enrolling" points at something that cannot start, and leaves somebody
 * waiting on an admin believing they are waiting on learners.
 *
 * It says what opens instead, and nothing more — the application's own status
 * and what is left of the review are `TeacherApplicationBanner`'s job,
 * directly above this on the same page, and repeating them here would give
 * one answer two voices.
 */
function AwaitingApprovalDashboard() {
  const opens = [
    {
      icon: BookOpen,
      title: "Build and publish courses",
      text: "Modules, lessons, assignments and quizzes, with your own students enrolled on them.",
    },
    {
      icon: Video,
      title: "Schedule live classes",
      text: "Your own video classroom, with a whiteboard, a register and notes written up afterwards.",
    },
    {
      icon: TrendingUp,
      title: "Follow every learner",
      text: "Progress, grades and submissions waiting on you — which is what fills this page.",
    },
    {
      icon: MessageCircle,
      title: "Talk to your cohort",
      text: "The War Room chat for each course you teach, and messages with the rest of the team.",
    },
  ];

  return (
    <PortalCard className="p-8 sm:p-10">
      <div className="flex flex-col items-center gap-3 text-center">
        <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-soft text-cn-p-soft-ink">
          <Clock3 className="h-6 w-6" />
        </span>
        <h2 className="text-xl font-bold tracking-[-0.015em] text-cn-p-ink sm:text-2xl">
          Your dashboard fills in once you are approved
        </h2>
        <p className="max-w-[58ch] text-sm leading-relaxed font-light text-cn-p-ink-2">
          These figures come from the courses you teach and the people on them, so there
          is nothing to show yet. Nothing here is waiting on you — an admin is reading
          your application, and this is what opens when they approve it.
        </p>
      </div>

      <div className="mt-8 grid gap-3 sm:grid-cols-2">
        {opens.map((item) => (
          <div
            key={item.title}
            className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-4"
          >
            <span className="grid h-9 w-9 flex-none place-items-center rounded-lg border border-cn-p-line bg-cn-p-card text-cn-p-accent">
              <item.icon className="h-[18px] w-[18px]" />
            </span>
            <div className="min-w-0">
              <p className="text-[13px] font-semibold text-cn-p-ink">{item.title}</p>
              <p className="mt-0.5 text-xs leading-relaxed font-light text-cn-p-ink-2">
                {item.text}
              </p>
            </div>
          </div>
        ))}
      </div>

      <p className="mt-6 text-center text-xs font-light text-cn-p-ink-2">
        Messages and your profile stay open in the meantime — both are in the sidebar.
      </p>
    </PortalCard>
  );
}

export default function DashboardTab({ students }) {
  const { user } = useAuth();
  // Nothing on this screen is reachable for an unapproved teacher, including
  // the AI assessment below — see `AwaitingApprovalDashboard`.
  const { isAwaitingApproval } = useTeacherApprovalState();
  const teacherFirstName = (user?.name || "").trim().split(" ")[0] || "";
  const {
    data: dashboardData,
    status: dashboardStatus,
    error: dashboardError,
    loadDashboard,
  } = useTeacherDashboard();

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const [aiPrompt, setAiPrompt] = useState('Analyze cohort metrics and generate a strategic compliance risk assessment briefing.');
  const [aiReport, setAiReport] = useState('');
  const [isGeneratingAiReport, setIsGeneratingAiReport] = useState(false);

  const totalEnrollments = students.length;
  const averageComplianceScore = totalEnrollments
    ? Math.round(students.reduce((acc, s) => acc + (s.average_score || 0), 0) / totalEnrollments)
    : 0;
  const averageProgress = totalEnrollments
    ? Math.round(students.reduce((acc, s) => acc + (s.average_progress || 0), 0) / totalEnrollments)
    : 0;
  const highlyActiveCount = students.filter((s) => (s.average_progress || 0) >= 80).length;
  // What the AI assessment below is allowed to run on: its whole input is the
  // roster, so with an empty one there is nothing to summarise.
  const hasCohort = totalEnrollments > 0;

  const dashboardStatistics = dashboardData?.statistics || {};
  const dashboardRecentActivities = dashboardData?.recent_activities || [];
  const dashboardProgressSummary = dashboardData?.progress_summary || [];
  const dashboardCharts = dashboardData?.charts || {};

  const isDashboardEmpty =
    dashboardStatus === 'succeeded' &&
    !(dashboardStatistics.my_courses > 0) &&
    !(dashboardStatistics.enrolled_students > 0) &&
    dashboardRecentActivities.length === 0 &&
    dashboardProgressSummary.length === 0;

  const liveMyCourses = dashboardStatistics.my_courses || 0;
  const liveEnrolledStudents = dashboardStatistics.enrolled_students || 0;
  const livePublishedLessons = dashboardStatistics.published_lessons || 0;
  const livePendingGrading = dashboardStatistics.pending_grading || 0;
  const liveTotalQuizzes = dashboardStatistics.total_quizzes || 0;
  const liveAverageProgress = Math.round(dashboardStatistics.average_student_progress || 0);

  // The design charts the ten biggest courses, not all of them: a teacher
  // here holds 38, and thirty-eight labels on one axis is an unreadable
  // smear. The headline count above each chart still covers the whole set.
  const CHART_COURSE_LIMIT = 10;

  const liveStudentsPerCourse = (dashboardCharts.students_per_course || [])
    .map((row) => ({
      name: row.course__title,
      Enrollments: row.count,
    }))
    .sort((a, b) => b.Enrollments - a.Enrollments)
    .slice(0, CHART_COURSE_LIMIT);

  const liveCompletionByCourse = (dashboardCharts.completion_by_course || [])
    .map((row) => ({
      name: row.course__title,
      Completion: Math.round(row.avg || 0),
    }))
    .sort((a, b) => b.Completion - a.Completion)
    .slice(0, CHART_COURSE_LIMIT);

  // Each chart is measured on its own: the two cards sit side by side from
  // `lg` up and stack below it, so they do not always have the same room.
  const [studentsChartRef, studentsChartWidth] = useMeasuredWidth();
  const [completionChartRef, completionChartWidth] = useMeasuredWidth();

  const studentsAxisTurned = axisNeedsTurnedLabels(
    studentsChartWidth,
    liveStudentsPerCourse.length,
  );
  const completionAxisTurned = axisNeedsTurnedLabels(
    completionChartWidth,
    liveCompletionByCourse.length,
  );

  const handleGenerateClassReport = async () => {
    setIsGeneratingAiReport(true);
    setAiReport('');

    const contextStr = students.map((s) => {
      const courseTitles = (s.courses || []).map((course) => course.title).join(", ") || "No courses";
      return `- ${s.name} (${s.email}) — Courses: ${courseTitles}. Progress: ${Math.round(s.average_progress || 0)}%, Quiz Average: ${Math.round(s.average_score || 0)}%, Status: ${s.status}.`;
    }).join("\n");

    const promptText = `
Below is the live student enrollment and quiz performance from our faculty registry. Analyze this data and provide a professional, specific summary.
Class Metrics Summary:
- Total Enrollments: ${totalEnrollments}
- Average Quiz Score: ${averageComplianceScore}%
- Average Curriculum Progress: ${averageProgress}%
- High Progress Students (80%+): ${highlyActiveCount}

Student Dossiers:
${contextStr}

User Teacher Prompt Request:
${aiPrompt}
`;

    try {
      const data = await requestAdvisorAdvice({
        scenario: promptText,
        advisorName: "Dean of Faculty & Curricula",
        systemPrompt: `You are the Lead Dean of academic operations and student risk analysis at Cool Nerdz.
Analyze the students scores, cohort strengths, compliance risks, and which manuals or guidelines the teacher needs to deploy.
Frame your advice beautifully in highly structural Markdown. Format with bullet points, strategic takeaway highlights, and recommendations for specific students who may be failing or excelling.`
      });
      if (data.advice) {
        setAiReport(data.advice);
      } else {
        // Both of these paths used to print a worked example naming students
        // who do not exist ("Devon Vance", "Julian Chen") with invented
        // scores beside them. On a teacher's own dashboard that reads as
        // their cohort, which is the one thing an assessment must never
        // fabricate — a failure says it failed.
        setAiReport(
          "### No assessment came back\n\nThe advisor replied with nothing. Your figures above are unaffected — try compiling the report again in a moment.",
        );
      }
    } catch (err) {
      console.error(err);
      setAiReport(
        "### The advisor could not be reached\n\nThis is a problem with the assessment service, not with your cohort — the figures above are read straight from your courses. Try again shortly, and tell an admin if it keeps failing.",
      );
    } finally {
      setIsGeneratingAiReport(false);
    }
  };

  // Before the figures, the skeletons and the AI panel: all three are about
  // courses and learners this account cannot have yet.
  if (isAwaitingApproval) {
    return (
      <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
        <AwaitingApprovalDashboard />
      </div>
    );
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      {(dashboardStatus === 'loading' || dashboardStatus === 'idle') && (
        <div
          className="grid grid-cols-[minmax(0,1fr)] gap-6"
          aria-busy="true"
          aria-label="Loading dashboard statistics"
        >
          <div className="h-40 animate-pulse rounded-cn-p bg-cn-p-page" />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="h-32 animate-pulse rounded-cn-p bg-cn-p-page" />
            ))}
          </div>
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="h-72 animate-pulse rounded-cn-p bg-cn-p-page" />
            <div className="h-72 animate-pulse rounded-cn-p bg-cn-p-page" />
          </div>
        </div>
      )}

      {dashboardStatus === 'failed' && (
        <PortalCard className="mx-auto flex max-w-lg flex-col items-center gap-3 p-10 text-center">
          <span className="grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
            <AlertCircle className="h-6 w-6" />
          </span>
          <h2 className="text-lg font-bold text-cn-p-ink">
            We couldn&apos;t load your dashboard
          </h2>
          <p className="text-sm text-cn-p-ink-2">{dashboardError}</p>
          <PortalButton size="sm" onClick={() => loadDashboard({ force: true })}>
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </PortalButton>
        </PortalCard>
      )}

      {/* An approved teacher with nothing yet. "No data" is true and useless:
          the thing standing between them and a full dashboard is a course,
          and they can make one right now — so this says that and offers the
          link rather than describing the absence. */}
      {dashboardStatus === 'succeeded' && isDashboardEmpty && (
        <PortalCard>
          <PortalEmpty
            icon={GraduationCap}
            title="Your dashboard is ready and waiting"
            text="Enrollments, progress and work waiting to be graded all fill in here. Build your first course and it starts from there."
          >
            <PortalButton
              as="link"
              href={portalHref(AUTH_ROLES.FACULTY, 'courses')}
              className="mt-2"
            >
              <Plus className="h-4 w-4" />
              Go to my courses
            </PortalButton>
          </PortalEmpty>
        </PortalCard>
      )}

      {dashboardStatus === 'succeeded' && !isDashboardEmpty && (
        <>
          {/* Live Student Portal Performance Feedback */}
          {/*<div id="live-compliance-feedback-panel" className="bg-gradient-to-r from-cn-p-accent/10 via-cn-p-accent/5 to-transparent border border-cn-p-soft rounded-2xl p-6 relative overflow-hidden">
            <div className="absolute right-0 top-0 bottom-0 w-1/3 opacity-10 bg-[radial-gradient(circle_at_right,_var(--tw-gradient-stops))] from-cn-p-accent to-transparent pointer-events-none" />
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative z-10">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                  <span className="text-[11px] text-cn-p-ink-2 font-bold">Real-time Portal Synchronization Active</span>
                </div>
                <h4 className="text-xl text-cn-p-ink font-bold">Scholar-Athlete Current Compliance Index</h4>
                <p className="text-sm text-cn-p-ink-2 mt-1 max-w-xl leading-relaxed font-sans">
                  Live average course completion across every cohort you teach, refreshed straight from the faculty dashboard API.
                </p>
              </div>

              <div className="flex flex-col sm:flex-row gap-4 shrink-0 w-full md:w-auto">
                <div className="sm:w-72 w-full bg-cn-p-card border border-cn-p-line p-4 rounded-xl flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[11px] text-cn-p-ink-2 font-bold">Aggregate Portal Score</span>
                      <span className="text-sm font-bold text-cn-p-soft-ink">{complianceIndex}%</span>
                    </div>

                    <div className="w-full bg-cn-p-page rounded-full h-3.5 overflow-hidden mb-2 relative">
                      <motion.div
                        className="bg-cn-p-accent h-full rounded-full"
                        initial={{ width: 0 }}
                        animate={{ width: `${complianceIndex}%` }}
                        transition={{ duration: 0.8, ease: "easeOut" }}
                      />
                    </div>
                  </div>

                  <div className="flex justify-between items-center text-[10px] text-cn-p-ink-2 mt-2">
                    <span>MIN: 0%</span>
                    <span className="text-cn-p-soft-ink font-bold">STABILITY: EXCELLENT</span>
                    <span>MAX: 100%</span>
                  </div>
                </div>

                <div className="sm:w-72 w-full bg-cn-p-card border border-cn-p-line p-4 rounded-xl flex flex-col justify-between">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[11px] text-cn-p-ink-2 font-bold">7-Day Compliance Trend</span>
                    <span className="text-[10px] font-bold text-emerald-600 flex items-center gap-0.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                      LIVE
                    </span>
                  </div>

                  <div className="h-16 w-full text-[8px] mt-1">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={liveTrendData} margin={{ top: 2, right: 2, left: -28, bottom: -5 }}>
                        <defs>
                          <linearGradient id="trendScoreColor" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#d97706" stopOpacity={0.25} />
                            <stop offset="95%" stopColor="#d97706" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <XAxis dataKey="date" stroke="#a8a29e" tickLine={false} axisLine={false} />
                        <YAxis allowDecimals={false} stroke="#a8a29e" tickLine={false} axisLine={false} />
                        <Tooltip
                          contentStyle={{ backgroundColor: '#1c1917', border: '1px solid #44403c', borderRadius: '8px', padding: '4px' }}
                          labelStyle={{ color: '#fff', fontSize: '8px', fontStyle: 'normal' }}
                          itemStyle={{ color: '#f59e0b', fontSize: '8px', padding: '0' }}
                        />
                        <Area type="monotone" dataKey="Activity" stroke="#d97706" fillOpacity={1} fill="url(#trendScoreColor)" strokeWidth={2} name="Activity" />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
          </div>
          </div> */}

          {/* The design's hero band: the greeting, the one number that
              decides what the teacher does next, and the way to it. */}
          <PortalCard tone="accent" className="p-8">
            <p className="text-sm font-semibold text-white/80">
              Welcome back{teacherFirstName ? `, ${teacherFirstName}` : ""}
            </p>
            <h2 className="mt-2 text-[26px] leading-[1.2] font-bold tracking-[-0.015em]">
              {livePendingGrading} submission{livePendingGrading === 1 ? "" : "s"} waiting
              for your grade.
            </h2>
            <p className="mt-1 text-white/80">
              {liveEnrolledStudents} students across {liveMyCourses} course
              {liveMyCourses === 1 ? "" : "s"}, averaging {liveAverageProgress}% progress.
            </p>
          </PortalCard>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <PortalStat
              label="My courses"
              value={liveMyCourses}
              hint="Courses assigned to you"
              icon={BookOpen}
            />
            <PortalStat
              label="Enrolled students"
              value={liveEnrolledStudents}
              hint="Active learners across your courses"
              icon={Users}
              tone="ok"
            />
            <PortalStat
              label="Published lessons"
              value={livePublishedLessons}
              hint="Lessons available in your courses"
              icon={BookText}
            />
            <PortalStat
              label="Pending grading"
              value={livePendingGrading}
              hint="Submissions awaiting your review"
              icon={ClipboardList}
              tone="warn"
            />
            <PortalStat
              label="Total quizzes"
              value={liveTotalQuizzes}
              hint="Quizzes across your courses"
              icon={CircleHelp}
            />
            <PortalStat
              label="Average student progress"
              value={`${liveAverageProgress}%`}
              hint="Across everyone you teach"
              icon={TrendingUp}
              tone="ok"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">

            <PortalCard>
              <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-cn-p-line px-5 py-4">
                <h3 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
                  Enrolled students by course
                </h3>
                <span className="text-sm text-cn-p-ink-2">
                  {liveStudentsPerCourse.length < liveMyCourses
                    ? `Top ${liveStudentsPerCourse.length} of ${liveMyCourses}`
                    : `${liveMyCourses} course${liveMyCourses === 1 ? "" : "s"}`}
                </span>
              </div>

              <div
                ref={studentsChartRef}
                className="h-80 w-full p-5 text-sm sm:h-72"
              >
                {liveStudentsPerCourse.length === 0 ? (
                  <PortalEmpty
                    icon={BookOpen}
                    title="No enrollment data yet"
                    text="Student counts per course appear once enrollments come in."
                  />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={liveStudentsPerCourse} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e3e7f0" />
                      <XAxis
                        dataKey="name"
                        stroke="#6b7280"
                        interval={0}
                        height={studentsAxisTurned ? 64 : 42}
                        tick={<CourseAxisTick turned={studentsAxisTurned} />}
                      />
                      <YAxis allowDecimals={false} stroke="#6b7280" tick={{ fontSize: 12 }} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#111827', border: 'none', borderRadius: '10px' }}
                        labelStyle={{ color: '#fff', fontWeight: 700 }}
                        itemStyle={{ color: '#c7d0e6' }}
                      />
                      <Bar dataKey="Enrollments" fill="#2450e6" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </PortalCard>

            <PortalCard>
              <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-b border-cn-p-line px-5 py-4">
                <h3 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
                  Average completion by course
                </h3>
                <span className="text-sm text-cn-p-ink-2">
                  {liveCompletionByCourse.length < liveMyCourses
                    ? `Top ${liveCompletionByCourse.length} of ${liveMyCourses}`
                    : `${liveMyCourses} course${liveMyCourses === 1 ? "" : "s"}`}
                </span>
              </div>

              <div
                ref={completionChartRef}
                className="h-80 w-full p-5 text-sm sm:h-72"
              >
                {liveCompletionByCourse.length === 0 ? (
                  <PortalEmpty
                    icon={TrendingUp}
                    title="No progress data yet"
                    text="Course completion averages fill in as learners work through the material."
                  />
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={liveCompletionByCourse} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e3e7f0" />
                      <XAxis
                        dataKey="name"
                        stroke="#6b7280"
                        interval={0}
                        height={completionAxisTurned ? 64 : 42}
                        tick={<CourseAxisTick turned={completionAxisTurned} />}
                      />
                      <YAxis allowDecimals={false} domain={[0, 100]} stroke="#6b7280" tick={{ fontSize: 12 }} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#111827', border: 'none', borderRadius: '10px' }}
                        labelStyle={{ color: '#fff', fontWeight: 700 }}
                        itemStyle={{ color: '#c7d0e6' }}
                        formatter={(value) => [`${value}%`, 'Completion']}
                      />
                      <Bar dataKey="Completion" fill="#2450e6" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </PortalCard>
          </div>
        </>
      )}

      {/* The design's "AI cohort assessment" block — a soft panel inside the
          dashboard rather than a dark band of its own, so it reads as one more
          card on the page. */}
      <PortalCard className="p-6 md:p-8">
        <div className="max-w-3xl">
          <div className="flex items-center gap-2">
            <PortalPill tone="blue">AI advisory</PortalPill>
          </div>

          <h3 className="mt-3 text-xl font-bold tracking-[-0.01em] text-cn-p-ink">
            Cohort assessment
          </h3>
          <p className="mt-1 text-cn-p-ink-2">
            A summary of where your cohort is stuck, built from progress, grades and
            activity across your courses.
          </p>

          {/* The assessment is only ever as good as the roster behind it. Run
              against nobody it returns a confident briefing about a cohort
              that does not exist, so the control is closed until there is one
              and says which. */}
          {!hasCohort && (
            <p className="mt-3 flex items-start gap-2 rounded-xl border border-cn-p-line bg-cn-p-page p-3 text-sm font-light text-cn-p-ink-2">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-cn-p-ink-2" />
              <span>
                Nobody is enrolled on your courses yet, so there is nothing to assess.
                This opens as soon as your first students join.
              </span>
            </p>
          )}

          <div className="mt-5 flex flex-col gap-3 sm:flex-row">
            <input
              type="text"
              value={aiPrompt}
              onChange={(e) => setAiPrompt(e.target.value)}
              aria-label="What should the assessment focus on?"
              disabled={!hasCohort}
              className="h-11 flex-grow rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3 text-sm text-cn-p-ink transition outline-none placeholder:text-cn-p-muted focus:border-cn-p-accent disabled:cursor-not-allowed disabled:opacity-60"
              placeholder="What should the assessment focus on?"
            />
            <PortalButton
              onClick={handleGenerateClassReport}
              disabled={isGeneratingAiReport || !hasCohort}
              title={
                hasCohort
                  ? "Compile the assessment"
                  : "There is nobody enrolled to assess yet"
              }
              className="flex-none"
            >
              {isGeneratingAiReport ? (
                <>
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-transparent" />
                  Compiling...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Compile report
                </>
              )}
            </PortalButton>
          </div>

          {(isGeneratingAiReport || aiReport) && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-6 rounded-cn-p bg-cn-p-page p-5"
            >
              <div className="mb-4 flex items-center gap-2 border-b border-cn-p-line pb-3">
                <GraduationCap className="h-4 w-4 text-cn-p-accent" />
                <span className="text-sm font-bold text-cn-p-ink">Assessment briefing</span>
              </div>

              <div className="max-w-none space-y-3 text-sm leading-relaxed text-cn-p-ink-2">
                {aiReport ? (
                  <MarkdownMiniRenderer text={aiReport} className="select-text select-all" />
                ) : (
                  <div className="space-y-3 py-4">
                    <div className="h-4 w-3/4 animate-pulse rounded bg-cn-p-track" />
                    <div className="h-4 w-5/6 animate-pulse rounded bg-cn-p-track" />
                    <div className="h-4 w-2/3 animate-pulse rounded bg-cn-p-track" />
                    <div className="h-4 w-1/2 animate-pulse rounded bg-cn-p-track" />
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </div>
      </PortalCard>
    </div>
  );
}
