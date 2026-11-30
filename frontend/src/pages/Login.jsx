
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useNavigate } from 'react-router-dom';

const API_URL = 'https://eliteauto-ai-system.onrender.com';

function Login() {
  const [credentials, setCredentials] = useState({
    email: '',
    password: ''
  });

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showPass, setShowPass] = useState(false);
  const [toast, setToast] = useState(null);

  const navigate = useNavigate();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, []);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3000);
  };

  const handleChange = (e) => {
    setCredentials(prev => ({
      ...prev,
      [e.target.name]: e.target.value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (isSubmitting) return;

    const email = credentials.email.trim().toLowerCase();
    const password = credentials.password;

    if (!email || !password) {
      showToast('Please enter email and password.', 'error');
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await axios.post(
        `${API_URL}/api/users/login`,
        {
          email,
          password
        },
        {
          headers: {
            'Content-Type': 'application/json'
          },
          timeout: 60000
        }
      );

      const user = response.data;

      if (!user || !user.user_id && !user.id) {
        throw new Error('Invalid login response from server.');
      }

      // Store authenticated user
      localStorage.setItem('loggedInUser', JSON.stringify(user));

      showToast(`Welcome back, ${user.firstName || user.first_name || 'User'}! 🎉`);

      setTimeout(() => {
        navigate('/');
      }, 1200);

    } catch (error) {
      console.error('Login Error:', {
        message: error.message,
        status: error.response?.status,
        response: error.response?.data
      });

      if (error.response?.status === 401 ||
          error.response?.status === 403) {
        showToast('Invalid email or password!', 'error');
      } else if (error.response) {
        showToast(
          error.response.data?.message || 'Login failed. Please try again.',
          'error'
        );
      } else if (error.code === 'ECONNABORTED') {
        showToast('Server is taking too long. Try again.', 'error');
      } else {
        showToast('Cannot connect to server. Please try again.', 'error');
      }

    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="font-sans min-h-screen flex items-center justify-center relative overflow-hidden bg-slate-50 dark:bg-[#0d1117] transition-colors duration-300">

      <style>{`
        @keyframes fadeUp {
          from { opacity:0; transform:translateY(20px); }
          to { opacity:1; transform:translateY(0); }
        }
        .fade-up {
          animation: fadeUp 0.5s cubic-bezier(.4,0,.2,1) forwards;
        }
        @keyframes float {
          0%,100% { transform:translateY(0); }
          50% { transform:translateY(-10px); }
        }
        .float { animation: float 4s ease-in-out infinite; }
        @keyframes spin-slow {
          to { transform: rotate(360deg); }
        }
        .spin-slow { animation: spin-slow 12s linear infinite; }

        input:-webkit-autofill {
          -webkit-box-shadow: 0 0 0 1000px #f8fafc inset !important;
          -webkit-text-fill-color: #0f172a !important;
        }
        html.dark input:-webkit-autofill {
          -webkit-box-shadow: 0 0 0 1000px #1a2228 inset !important;
          -webkit-text-fill-color: #fff !important;
        }
      `}</style>

      {/* Background */}
      <div
        className="absolute inset-0 opacity-10 dark:opacity-[0.025]"
        style={{
          backgroundImage: 'radial-gradient(currentColor 1px,transparent 1px)',
          backgroundSize: '28px 28px'
        }}
      />

      {/* Glow blobs */}
      <div
        className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] rounded-full pointer-events-none"
        style={{
          background: 'radial-gradient(circle,rgba(0,150,255,0.12) 0%,transparent 70%)'
        }}
      />

      <div
        className="absolute bottom-[-20%] right-[-10%] w-[500px] h-[500px] rounded-full pointer-events-none"
        style={{
          background: 'radial-gradient(circle,rgba(0,150,255,0.08) 0%,transparent 70%)'
        }}
      />

      {/* Decorative rings */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[700px] rounded-full border border-slate-200 dark:border-white/[0.03] pointer-events-none" />

      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[500px] rounded-full border border-slate-200 dark:border-white/[0.04] pointer-events-none spin-slow" />

      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[300px] h-[300px] rounded-full border border-[#0096ff]/20 dark:border-[#0096ff]/[0.06] pointer-events-none" />

      {/* Toast */}
      {toast && (
        <div
          className={`fixed top-6 right-6 z-[300] min-w-[280px] p-4 rounded-2xl shadow-2xl border-l-4 flex items-center gap-3 bg-white dark:bg-[#11181f] text-slate-900 dark:text-white transition-colors ${
            toast.type === 'success'
              ? 'border-[#0096ff]'
              : 'border-red-500'
          }`}
        >
          <span className="text-xl">
            {toast.type === 'success' ? '✅' : '⚠️'}
          </span>

          <p className="font-bold text-[11px] uppercase tracking-widest">
            {toast.message}
          </p>
        </div>
      )}

      {/* Login card */}
      <div className="relative z-10 w-full max-w-md px-4 fade-up">

        {/* Logo */}
        <div className="text-center mb-8">
          <div
            className="inline-flex items-center justify-center w-16 h-16 rounded-2xl mb-5 float relative"
            style={{
              background: 'rgba(0,150,255,0.12)',
              border: '1px solid rgba(0,150,255,0.2)'
            }}
          >
            <div
              className="absolute inset-0 rounded-2xl"
              style={{
                boxShadow: '0 0 30px rgba(0,150,255,0.2)'
              }}
            />

            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#0096ff"
              strokeWidth={1.8}
              strokeLinecap="round"
              strokeLinejoin="round"
              className="w-8 h-8 relative z-10"
            >
              <path d="M16.5 10.5V6.75a4.5 4.5 0 10-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 002.25-2.25v-6.75a2.25 2.25 0 00-2.25-2.25H6.75a2.25 2.25 0 00-2.25 2.25v6.75a2.25 2.25 0 002.25 2.25z" />
            </svg>
          </div>

          <h1 className="text-4xl font-black text-slate-900 dark:text-white uppercase tracking-tighter mb-1 transition-colors">
            Dealer <span className="text-[#0096ff]">Portal</span>
          </h1>

          <div className="w-16 h-0.5 bg-gradient-to-r from-transparent via-[#0096ff] to-transparent mx-auto mt-3 mb-3" />

          <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">
            Authorized Personnel Only
          </p>
        </div>

        {/* Card */}
        <div
          className="bg-white dark:bg-[#11181f] border border-slate-200 dark:border-white/[0.07] rounded-2xl shadow-xl dark:shadow-2xl overflow-hidden transition-colors"
          style={{
            boxShadow: '0 25px 60px rgba(0,0,0,0.1)'
          }}
        >
          <div className="h-0.5 bg-gradient-to-r from-transparent via-[#0096ff] to-transparent" />

          <div className="p-8">

            <form onSubmit={handleSubmit} className="space-y-5">

              {/* Email */}
              <div>
                <label className="block text-[8px] font-black uppercase tracking-widest text-slate-500 dark:text-slate-500 mb-2">
                  Email Address
                </label>

                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 dark:text-slate-500">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                  </div>

                  <input
                    type="email"
                    name="email"
                    value={credentials.email}
                    onChange={handleChange}
                    required
                    autoComplete="email"
                    className="w-full bg-slate-50 dark:bg-[#1a2228] border border-slate-200 dark:border-white/[0.07] focus:border-[#0096ff]/50 text-slate-900 dark:text-white text-sm font-medium pl-11 pr-4 py-3.5 rounded-xl outline-none transition-colors placeholder:text-slate-400 dark:placeholder:text-slate-600"
                    placeholder="admin@eliteauto.lk"
                  />
                </div>
              </div>

              {/* Password */}
              <div>
                <label className="block text-[8px] font-black uppercase tracking-widest text-slate-500 dark:text-slate-500 mb-2">
                  Password
                </label>

                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 dark:text-slate-500">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                    </svg>
                  </div>

                  <input
                    type={showPass ? 'text' : 'password'}
                    name="password"
                    value={credentials.password}
                    onChange={handleChange}
                    required
                    autoComplete="current-password"
                    className="w-full bg-slate-50 dark:bg-[#1a2228] border border-slate-200 dark:border-white/[0.07] focus:border-[#0096ff]/50 text-slate-900 dark:text-white text-sm font-medium pl-11 pr-12 py-3.5 rounded-xl outline-none transition-colors placeholder:text-slate-400 dark:placeholder:text-slate-600"
                    placeholder="••••••••"
                  />

                  <button
                    type="button"
                    onClick={() => setShowPass(!showPass)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300 transition-colors"
                  >
                    {showPass ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>

              {/* Submit */}
              <button
                type="submit"
                disabled={isSubmitting}
                className={`w-full flex items-center justify-center gap-2.5 py-3.5 text-white font-black uppercase tracking-widest text-xs rounded-xl transition-all shadow-md dark:shadow-lg mt-2 ${
                  isSubmitting
                    ? 'bg-slate-500 dark:bg-slate-600 cursor-not-allowed opacity-70'
                    : 'bg-[#0096ff] hover:bg-[#0080e6] shadow-[#0096ff]/25 hover:shadow-[#0096ff]/40'
                }`}
                style={{
                  boxShadow: isSubmitting
                    ? undefined
                    : '0 8px 24px rgba(0,150,255,0.25)'
                }}
              >
                {isSubmitting ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Authenticating...
                  </>
                ) : (
                  <>
                    Secure Login
                    <span>→</span>
                  </>
                )}
              </button>

            </form>

            {/* Footer */}
            <div className="mt-6 pt-5 border-t border-slate-100 dark:border-white/[0.05] text-center">
              <p className="text-[8px] font-bold text-slate-500 dark:text-slate-600 uppercase tracking-widest mb-1">
                Forgot your password?
              </p>

              <button
                type="button"
                className="text-[#0096ff] hover:text-slate-900 dark:hover:text-white text-[10px] font-bold transition-colors uppercase tracking-widest"
              >
                Contact System Administrator
              </button>
            </div>

          </div>

          <div className="h-0.5 bg-gradient-to-r from-transparent via-slate-200 dark:via-white/[0.04] to-transparent" />
        </div>

        {/* Security note */}
        <div className="mt-5 flex items-center justify-center gap-2 text-[8px] font-bold text-slate-500 dark:text-slate-600 uppercase tracking-widest">
          <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
          </svg>

          Secured connection • EliteAuto {new Date().getFullYear()}
        </div>

      </div>
    </div>
  );
}

export default Login;
