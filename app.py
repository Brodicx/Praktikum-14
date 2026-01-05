import streamlit as st
import simpy
import random
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime

# Konfigurasi halaman
st.set_page_config(
    page_title="Simulasi Drive-Thru",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS untuk styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header"> Simulasi Sistem Drive-Thru</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Simulasi Sistem Logistik dan Antrean dengan SimPy | Pemodelan dan Simulasi</p>', unsafe_allow_html=True)

# Sidebar untuk parameter
st.sidebar.header("Parameter Simulasi")

# Input parameter
arrival_mean = st.sidebar.slider(
    "Rata-rata Waktu Kedatangan (menit)",
    min_value=1.0,
    max_value=10.0,
    value=5.0,
    step=0.5,
    help="Rata-rata waktu antar kedatangan kendaraan"
)

service_min = st.sidebar.slider(
    "Waktu Layanan Minimum (menit)",
    min_value=1.0,
    max_value=10.0,
    value=3.0,
    step=0.5
)

service_max = st.sidebar.slider(
    "Waktu Layanan Maksimum (menit)",
    min_value=1.0,
    max_value=15.0,
    value=7.0,
    step=0.5
)

sim_time = st.sidebar.slider(
    "Durasi Simulasi (menit)",
    min_value=100,
    max_value=2000,
    value=1000,
    step=100
)

num_cashiers_A = st.sidebar.number_input(
    "Jumlah Kasir - Skenario A",
    min_value=1,
    max_value=5,
    value=1,
    step=1
)

num_cashiers_B = st.sidebar.number_input(
    "Jumlah Kasir - Skenario B",
    min_value=1,
    max_value=5,
    value=2,
    step=1
)

random_seed = st.sidebar.number_input(
    "Random Seed",
    min_value=0,
    max_value=1000,
    value=42,
    step=1,
    help="Untuk hasil yang dapat direproduksi"
)

# Set random seed
random.seed(random_seed)
np.random.seed(random_seed)

# Fungsi-fungsi simulasi
def drive_thru_process(env, name, cashier, log, queue_log, service_min, service_max):
    arrival_time = env.now
    
    # Catat jumlah antrean saat kedatangan
    queue_length = len(cashier.queue)
    queue_log.append({
        "time": arrival_time,
        "queue_length": queue_length,
        "event": "arrival"
    })
    
    with cashier.request() as request:
        yield request
        service_start = env.now
        
        # Catat jumlah antrean saat mulai dilayani
        queue_length = len(cashier.queue)
        queue_log.append({
            "time": service_start,
            "queue_length": queue_length,
            "event": "service_start"
        })
        
        service_time = random.uniform(service_min, service_max)
        yield env.timeout(service_time)
        
        service_end = env.now
        
        # Catat jumlah antrean saat selesai
        queue_length = len(cashier.queue)
        queue_log.append({
            "time": service_end,
            "queue_length": queue_length,
            "event": "service_end"
        })

    log.append({
        "arrival_time": arrival_time,
        "service_start": service_start,
        "service_end": service_end,
        "waiting_time": service_start - arrival_time,
        "service_time": service_time,
        "total_time": service_end - arrival_time
    })

def vehicle_generator(env, cashier, log, queue_log, arrival_mean, service_min, service_max):
    i = 0
    while True:
        interarrival = random.expovariate(1 / arrival_mean)
        yield env.timeout(interarrival)
        i += 1
        env.process(drive_thru_process(env, f"Vehicle-{i}", cashier, log, queue_log, service_min, service_max))

def run_simulation(num_cashiers, arrival_mean, service_min, service_max, sim_time):
    env = simpy.Environment()
    log = []
    queue_log = []
    cashier = simpy.Resource(env, capacity=num_cashiers)
    
    env.process(vehicle_generator(env, cashier, log, queue_log, arrival_mean, service_min, service_max))
    env.run(until=sim_time)
    
    if len(log) == 0:
        return None, None
    
    df_log = pd.DataFrame(log)
    df_queue = pd.DataFrame(queue_log)
    
    return df_log, df_queue

def sample_queue_data(df_queue, interval, sim_time):
    """Sample queue data setiap interval waktu"""
    sampled = []
    current_time = 0
    while current_time <= sim_time:
        mask = df_queue['time'] <= current_time
        if mask.any():
            latest = df_queue[mask].iloc[-1]
            sampled.append({
                'time': current_time,
                'queue_length': latest['queue_length']
            })
        current_time += interval
    return pd.DataFrame(sampled)

# Tombol untuk menjalankan simulasi
if st.sidebar.button("🚀 Jalankan Simulasi", type="primary", use_container_width=True):
    with st.spinner("Menjalankan simulasi... Mohon tunggu..."):
        # Jalankan simulasi untuk kedua skenario
        df_A, queue_A = run_simulation(num_cashiers_A, arrival_mean, service_min, service_max, sim_time)
        df_B, queue_B = run_simulation(num_cashiers_B, arrival_mean, service_min, service_max, sim_time)
        
        if df_A is None or df_B is None:
            st.error("⚠️ Simulasi tidak menghasilkan data. Coba ubah parameter atau perpanjang durasi simulasi.")
        else:
            # Simpan hasil ke session state
            st.session_state['df_A'] = df_A
            st.session_state['queue_A'] = queue_A
            st.session_state['df_B'] = df_B
            st.session_state['queue_B'] = queue_B
            st.session_state['sim_time'] = sim_time
            st.session_state['num_cashiers_A'] = num_cashiers_A
            st.session_state['num_cashiers_B'] = num_cashiers_B
            
            st.success("✅ Simulasi selesai!")

# Tampilkan hasil jika sudah ada
if 'df_A' in st.session_state and 'df_B' in st.session_state:
    df_A = st.session_state['df_A']
    queue_A = st.session_state['queue_A']
    df_B = st.session_state['df_B']
    queue_B = st.session_state['queue_B']
    sim_time = st.session_state['sim_time']
    num_cashiers_A = st.session_state['num_cashiers_A']
    num_cashiers_B = st.session_state['num_cashiers_B']
    
    # Tab untuk berbagai visualisasi
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Ringkasan", 
        "📈 Histogram", 
        "⏱️ Antrean", 
        "📋 Perbandingan", 
        "💡 Analisis"
    ])
    
    with tab1:
        st.header("📊 Ringkasan Hasil Simulasi")
        
        # Metrik untuk Skenario A
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"🔵 Skenario A ({num_cashiers_A} Kasir)")
            st.metric("Total Kendaraan", len(df_A))
            st.metric("Rata-rata Waktu Tunggu", f"{df_A['waiting_time'].mean():.2f} menit")
            st.metric("Median Waktu Tunggu", f"{df_A['waiting_time'].median():.2f} menit")
            st.metric("Waktu Tunggu Maksimum", f"{df_A['waiting_time'].max():.2f} menit")
            st.metric("Rata-rata Waktu Layanan", f"{df_A['service_time'].mean():.2f} menit")
            st.metric("Rata-rata Total Waktu di Sistem", f"{df_A['total_time'].mean():.2f} menit")
            utilization_A = (df_A['service_time'].sum() / (sim_time * num_cashiers_A)) * 100
            st.metric("Utilization", f"{utilization_A:.2f}%")
        
        with col2:
            st.subheader(f"🟢 Skenario B ({num_cashiers_B} Kasir)")
            st.metric("Total Kendaraan", len(df_B))
            st.metric("Rata-rata Waktu Tunggu", f"{df_B['waiting_time'].mean():.2f} menit")
            st.metric("Median Waktu Tunggu", f"{df_B['waiting_time'].median():.2f} menit")
            st.metric("Waktu Tunggu Maksimum", f"{df_B['waiting_time'].max():.2f} menit")
            st.metric("Rata-rata Waktu Layanan", f"{df_B['service_time'].mean():.2f} menit")
            st.metric("Rata-rata Total Waktu di Sistem", f"{df_B['total_time'].mean():.2f} menit")
            utilization_B = (df_B['service_time'].sum() / (sim_time * num_cashiers_B)) * 100
            st.metric("Utilization", f"{utilization_B:.2f}%")
        
        # Perbandingan
        st.subheader("📉 Perbandingan")
        waiting_improvement = ((df_A['waiting_time'].mean() - df_B['waiting_time'].mean()) / df_A['waiting_time'].mean()) * 100
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                "Penurunan Waktu Tunggu",
                f"{waiting_improvement:.2f}%",
                delta=f"{df_A['waiting_time'].mean() - df_B['waiting_time'].mean():.2f} menit"
            )
        with col2:
            st.metric(
                "Selisih Total Kendaraan",
                f"{len(df_B) - len(df_A):+d}",
                delta=f"{((len(df_B) - len(df_A)) / len(df_A) * 100):.2f}%" if len(df_A) > 0 else "0%"
            )
        with col3:
            queue_A_sampled = sample_queue_data(queue_A, 5, sim_time)
            queue_B_sampled = sample_queue_data(queue_B, 5, sim_time)
            queue_improvement = ((queue_A_sampled['queue_length'].mean() - queue_B_sampled['queue_length'].mean()) / 
                                queue_A_sampled['queue_length'].mean() * 100) if queue_A_sampled['queue_length'].mean() > 0 else 0
            st.metric(
                "Penurunan Panjang Antrean",
                f"{queue_improvement:.2f}%",
                delta=f"{queue_A_sampled['queue_length'].mean() - queue_B_sampled['queue_length'].mean():.2f} kendaraan"
            )
    
    with tab2:
        st.header("📈 Histogram Waktu Tunggu")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader(f"Skenario A ({num_cashiers_A} Kasir)")
            fig1, ax1 = plt.subplots(figsize=(10, 6))
            ax1.hist(df_A["waiting_time"], bins=30, edgecolor='black', alpha=0.7, color='skyblue')
            ax1.axvline(df_A["waiting_time"].mean(), color='red', linestyle='--', 
                        label=f'Rata-rata: {df_A["waiting_time"].mean():.2f} menit')
            ax1.set_xlabel("Waktu Tunggu (menit)")
            ax1.set_ylabel("Jumlah Kendaraan")
            ax1.set_title(f"Histogram Waktu Tunggu - Skenario A ({num_cashiers_A} Kasir)")
            ax1.legend()
            ax1.grid(alpha=0.3)
            st.pyplot(fig1)
        
        with col2:
            st.subheader(f"Skenario B ({num_cashiers_B} Kasir)")
            fig2, ax2 = plt.subplots(figsize=(10, 6))
            ax2.hist(df_B["waiting_time"], bins=30, edgecolor='black', alpha=0.7, color='lightgreen')
            ax2.axvline(df_B["waiting_time"].mean(), color='red', linestyle='--', 
                        label=f'Rata-rata: {df_B["waiting_time"].mean():.2f} menit')
            ax2.set_xlabel("Waktu Tunggu (menit)")
            ax2.set_ylabel("Jumlah Kendaraan")
            ax2.set_title(f"Histogram Waktu Tunggu - Skenario B ({num_cashiers_B} Kasir)")
            ax2.legend()
            ax2.grid(alpha=0.3)
            st.pyplot(fig2)
        
        # Perbandingan side-by-side
        st.subheader("Perbandingan Histogram")
        fig3, (ax3, ax4) = plt.subplots(1, 2, figsize=(14, 6))
        
        ax3.hist(df_A["waiting_time"], bins=30, edgecolor='black', alpha=0.7, color='skyblue')
        ax3.axvline(df_A["waiting_time"].mean(), color='red', linestyle='--', linewidth=2)
        ax3.set_xlabel("Waktu Tunggu (menit)")
        ax3.set_ylabel("Jumlah Kendaraan")
        ax3.set_title(f"Skenario A: {num_cashiers_A} Kasir")
        ax3.grid(alpha=0.3)
        
        ax4.hist(df_B["waiting_time"], bins=30, edgecolor='black', alpha=0.7, color='lightgreen')
        ax4.axvline(df_B["waiting_time"].mean(), color='red', linestyle='--', linewidth=2)
        ax4.set_xlabel("Waktu Tunggu (menit)")
        ax4.set_ylabel("Jumlah Kendaraan")
        ax4.set_title(f"Skenario B: {num_cashiers_B} Kasir")
        ax4.grid(alpha=0.3)
        
        plt.tight_layout()
        st.pyplot(fig3)
    
    with tab3:
        st.header("⏱️ Jumlah Antrean Seiring Waktu")
        
        queue_A_sampled = sample_queue_data(queue_A, 5, sim_time)
        queue_B_sampled = sample_queue_data(queue_B, 5, sim_time)
        
        fig, ax = plt.subplots(figsize=(14, 6))
        ax.plot(queue_A_sampled['time'], queue_A_sampled['queue_length'], 
                label=f'Skenario A ({num_cashiers_A} Kasir)', linewidth=2, alpha=0.8, color='skyblue')
        ax.plot(queue_B_sampled['time'], queue_B_sampled['queue_length'], 
                label=f'Skenario B ({num_cashiers_B} Kasir)', linewidth=2, alpha=0.8, color='lightgreen')
        ax.set_xlabel("Waktu Simulasi (menit)")
        ax.set_ylabel("Jumlah Kendaraan dalam Antrean")
        ax.set_title("Jumlah Antrean Seiring Waktu")
        ax.legend(fontsize=11)
        ax.grid(alpha=0.3)
        ax.set_xlim(0, sim_time)
        st.pyplot(fig)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Rata-rata Panjang Antrean A", f"{queue_A_sampled['queue_length'].mean():.2f} kendaraan")
            st.metric("Maksimum Panjang Antrean A", f"{queue_A_sampled['queue_length'].max()} kendaraan")
        with col2:
            st.metric("Rata-rata Panjang Antrean B", f"{queue_B_sampled['queue_length'].mean():.2f} kendaraan")
            st.metric("Maksimum Panjang Antrean B", f"{queue_B_sampled['queue_length'].max()} kendaraan")
    
    with tab4:
        st.header("📋 Tabel Perbandingan Lengkap")
        
        queue_A_sampled = sample_queue_data(queue_A, 5, sim_time)
        queue_B_sampled = sample_queue_data(queue_B, 5, sim_time)
        
        comparison_data = {
            'Metrik': [
                'Total Kendaraan Dilayani',
                'Rata-rata Waktu Tunggu (menit)',
                'Median Waktu Tunggu (menit)',
                'Waktu Tunggu Maksimum (menit)',
                'Rata-rata Waktu Layanan (menit)',
                'Rata-rata Total Waktu di Sistem (menit)',
                'Rata-rata Panjang Antrean',
                'Maksimum Panjang Antrean',
                'Utilization (%)'
            ],
            f'Skenario A ({num_cashiers_A} Kasir)': [
                len(df_A),
                f"{df_A['waiting_time'].mean():.2f}",
                f"{df_A['waiting_time'].median():.2f}",
                f"{df_A['waiting_time'].max():.2f}",
                f"{df_A['service_time'].mean():.2f}",
                f"{df_A['total_time'].mean():.2f}",
                f"{queue_A_sampled['queue_length'].mean():.2f}",
                f"{queue_A_sampled['queue_length'].max()}",
                f"{(df_A['service_time'].sum() / (sim_time * num_cashiers_A)) * 100:.2f}"
            ],
            f'Skenario B ({num_cashiers_B} Kasir)': [
                len(df_B),
                f"{df_B['waiting_time'].mean():.2f}",
                f"{df_B['waiting_time'].median():.2f}",
                f"{df_B['waiting_time'].max():.2f}",
                f"{df_B['service_time'].mean():.2f}",
                f"{df_B['total_time'].mean():.2f}",
                f"{queue_B_sampled['queue_length'].mean():.2f}",
                f"{queue_B_sampled['queue_length'].max()}",
                f"{(df_B['service_time'].sum() / (sim_time * num_cashiers_B)) * 100:.2f}"
            ],
            'Perbaikan': [
                f"{len(df_B) - len(df_A):+d}",
                f"{(df_B['waiting_time'].mean() - df_A['waiting_time'].mean()):.2f}",
                f"{(df_B['waiting_time'].median() - df_A['waiting_time'].median()):.2f}",
                f"{(df_B['waiting_time'].max() - df_A['waiting_time'].max()):.2f}",
                f"{(df_B['service_time'].mean() - df_A['service_time'].mean()):.2f}",
                f"{(df_B['total_time'].mean() - df_A['total_time'].mean()):.2f}",
                f"{(queue_B_sampled['queue_length'].mean() - queue_A_sampled['queue_length'].mean()):.2f}",
                f"{(queue_B_sampled['queue_length'].max() - queue_A_sampled['queue_length'].max()):+d}",
                f"{((df_B['service_time'].sum() / (sim_time * num_cashiers_B)) - (df_A['service_time'].sum() / (sim_time * num_cashiers_A))) * 100:.2f}"
            ]
        }
        
        df_comparison = pd.DataFrame(comparison_data)
        st.dataframe(df_comparison, use_container_width=True, hide_index=True)
        
        # Visualisasi perbandingan metrik
        st.subheader("📊 Visualisasi Perbandingan Metrik")
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # 1. Rata-rata Waktu Tunggu
        axes[0, 0].bar([f'Skenario A\n({num_cashiers_A} Kasir)', f'Skenario B\n({num_cashiers_B} Kasir)'], 
                       [df_A['waiting_time'].mean(), df_B['waiting_time'].mean()],
                       color=['skyblue', 'lightgreen'], edgecolor='black', linewidth=2)
        axes[0, 0].set_ylabel('Rata-rata Waktu Tunggu (menit)')
        axes[0, 0].set_title('Rata-rata Waktu Tunggu')
        axes[0, 0].grid(alpha=0.3, axis='y')
        axes[0, 0].text(0, df_A['waiting_time'].mean(), f"{df_A['waiting_time'].mean():.2f}", 
                        ha='center', va='bottom', fontweight='bold')
        axes[0, 0].text(1, df_B['waiting_time'].mean(), f"{df_B['waiting_time'].mean():.2f}", 
                        ha='center', va='bottom', fontweight='bold')
        
        # 2. Median Waktu Tunggu
        axes[0, 1].bar([f'Skenario A\n({num_cashiers_A} Kasir)', f'Skenario B\n({num_cashiers_B} Kasir)'], 
                       [df_A['waiting_time'].median(), df_B['waiting_time'].median()],
                       color=['skyblue', 'lightgreen'], edgecolor='black', linewidth=2)
        axes[0, 1].set_ylabel('Median Waktu Tunggu (menit)')
        axes[0, 1].set_title('Median Waktu Tunggu')
        axes[0, 1].grid(alpha=0.3, axis='y')
        axes[0, 1].text(0, df_A['waiting_time'].median(), f"{df_A['waiting_time'].median():.2f}", 
                        ha='center', va='bottom', fontweight='bold')
        axes[0, 1].text(1, df_B['waiting_time'].median(), f"{df_B['waiting_time'].median():.2f}", 
                        ha='center', va='bottom', fontweight='bold')
        
        # 3. Rata-rata Panjang Antrean
        axes[1, 0].bar([f'Skenario A\n({num_cashiers_A} Kasir)', f'Skenario B\n({num_cashiers_B} Kasir)'], 
                       [queue_A_sampled['queue_length'].mean(), queue_B_sampled['queue_length'].mean()],
                       color=['skyblue', 'lightgreen'], edgecolor='black', linewidth=2)
        axes[1, 0].set_ylabel('Rata-rata Panjang Antrean')
        axes[1, 0].set_title('Rata-rata Panjang Antrean')
        axes[1, 0].grid(alpha=0.3, axis='y')
        axes[1, 0].text(0, queue_A_sampled['queue_length'].mean(), 
                        f"{queue_A_sampled['queue_length'].mean():.2f}", 
                        ha='center', va='bottom', fontweight='bold')
        axes[1, 0].text(1, queue_B_sampled['queue_length'].mean(), 
                        f"{queue_B_sampled['queue_length'].mean():.2f}", 
                        ha='center', va='bottom', fontweight='bold')
        
        # 4. Maksimum Panjang Antrean
        axes[1, 1].bar([f'Skenario A\n({num_cashiers_A} Kasir)', f'Skenario B\n({num_cashiers_B} Kasir)'], 
                       [queue_A_sampled['queue_length'].max(), queue_B_sampled['queue_length'].max()],
                       color=['skyblue', 'lightgreen'], edgecolor='black', linewidth=2)
        axes[1, 1].set_ylabel('Maksimum Panjang Antrean')
        axes[1, 1].set_title('Maksimum Panjang Antrean')
        axes[1, 1].grid(alpha=0.3, axis='y')
        axes[1, 1].text(0, queue_A_sampled['queue_length'].max(), 
                        f"{queue_A_sampled['queue_length'].max()}", 
                        ha='center', va='bottom', fontweight='bold')
        axes[1, 1].text(1, queue_B_sampled['queue_length'].max(), 
                        f"{queue_B_sampled['queue_length'].max()}", 
                        ha='center', va='bottom', fontweight='bold')
        
        plt.tight_layout()
        st.pyplot(fig)
    
    with tab5:
        st.header("💡 Analisis dan Kesimpulan")
        
        waiting_improvement = ((df_A['waiting_time'].mean() - df_B['waiting_time'].mean()) / df_A['waiting_time'].mean()) * 100
        queue_A_sampled = sample_queue_data(queue_A, 5, sim_time)
        queue_B_sampled = sample_queue_data(queue_B, 5, sim_time)
        queue_improvement = ((queue_A_sampled['queue_length'].mean() - queue_B_sampled['queue_length'].mean()) / 
                            queue_A_sampled['queue_length'].mean() * 100) if queue_A_sampled['queue_length'].mean() > 0 else 0
        
        st.subheader("📊 Hasil Analisis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            #### 🔵 Kinerja Skenario A (Baseline)
            - Sistem dengan **{} kasir** menunjukkan waktu tunggu rata-rata **{:.2f} menit**
            - Antrean cenderung panjang dengan rata-rata **{:.2f} kendaraan**
            - Utilization server: **{:.2f}%**
            """.format(
                num_cashiers_A,
                df_A['waiting_time'].mean(),
                queue_A_sampled['queue_length'].mean(),
                (df_A['service_time'].sum() / (sim_time * num_cashiers_A)) * 100
            ))
        
        with col2:
            st.markdown("""
            #### 🟢 Kinerja Skenario B (Perbaikan)
            - Sistem dengan **{} kasir** menunjukkan waktu tunggu rata-rata **{:.2f} menit**
            - Antrean lebih pendek dengan rata-rata **{:.2f} kendaraan**
            - Utilization server: **{:.2f}%**
            """.format(
                num_cashiers_B,
                df_B['waiting_time'].mean(),
                queue_B_sampled['queue_length'].mean(),
                (df_B['service_time'].sum() / (sim_time * num_cashiers_B)) * 100
            ))
        
        st.markdown("---")
        
        st.subheader("📈 Dampak Perbaikan")
        st.success(f"""
        ✅ **Penurunan Waktu Tunggu**: {waiting_improvement:.2f}% ({df_A['waiting_time'].mean() - df_B['waiting_time'].mean():.2f} menit)
        
        ✅ **Penurunan Panjang Antrean**: {queue_improvement:.2f}% ({queue_A_sampled['queue_length'].mean() - queue_B_sampled['queue_length'].mean():.2f} kendaraan)
        """)
        
        st.markdown("---")
        
        st.subheader("💰 Analisis Ekonomi Kualitatif")
        
        st.markdown("""
        #### ✅ Keuntungan Penambahan Kasir:
        - **Peningkatan Kepuasan Pelanggan**: Waktu tunggu yang lebih pendek meningkatkan pengalaman pelanggan
        - **Peningkatan Kapasitas**: Sistem dapat melayani lebih banyak kendaraan dalam waktu yang sama
        - **Pengurangan Risiko Kehilangan Pelanggan**: Antrean yang terlalu panjang dapat membuat pelanggan pergi ke kompetitor
        - **Fleksibilitas Operasional**: Sistem lebih tahan terhadap fluktuasi volume kendaraan
        
        #### ❌ Biaya Penambahan Kasir:
        - **Biaya Tenaga Kerja**: Gaji dan tunjangan untuk kasir tambahan
        - **Biaya Infrastruktur**: Mungkin perlu modifikasi layout drive-thru
        - **Biaya Pelatihan**: Pelatihan untuk kasir baru
        """)
        
        st.markdown("---")
        
        st.subheader("💡 Rekomendasi")
        st.info("""
        Berdasarkan analisis simulasi, penambahan kasir **layak dipertimbangkan** jika:
        
        1. ✅ Volume kendaraan tinggi dan konsisten
        2. ✅ Waktu tunggu saat ini mengakibatkan keluhan pelanggan
        3. ✅ Biaya operasional tambahan dapat diimbangi dengan peningkatan pendapatan
        4. ✅ Sistem saat ini sering mengalami antrean panjang (>3-4 kendaraan)
        
        **Catatan Penting:**
        - Simulasi ini menggunakan asumsi distribusi eksponensial untuk kedatangan dan distribusi uniform untuk waktu layanan
        - Hasil aktual dapat bervariasi tergantung pola kedatangan dan layanan yang sebenarnya
        - Disarankan untuk melakukan validasi dengan data historis sebelum implementasi
        """)
    
    # Download data
    st.sidebar.markdown("---")
    st.sidebar.subheader("💾 Download Data")
    
    if st.sidebar.button("📥 Download Data Skenario A", use_container_width=True):
        csv_A = df_A.to_csv(index=False)
        st.sidebar.download_button(
            label="Download CSV",
            data=csv_A,
            file_name=f"skenario_A_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    if st.sidebar.button("📥 Download Data Skenario B", use_container_width=True):
        csv_B = df_B.to_csv(index=False)
        st.sidebar.download_button(
            label="Download CSV",
            data=csv_B,
            file_name=f"skenario_B_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

else:
    st.info("Silakan atur parameter di sidebar dan klik tombol 'Jalankan Simulasi' untuk memulai.")
    
    # Tampilkan informasi tentang aplikasi
    st.markdown("""
    ### Tentang Aplikasi
    
    Aplikasi ini mensimulasikan sistem Drive-thru dengan satu jalur antrean dan server paralel (kasir) menggunakan SimPy.
    
    #### Fitur:
    - ⚙️ **Parameter yang Dapat Disesuaikan**: Atur waktu kedatangan, waktu layanan, dan jumlah kasir
    - 📊 **Visualisasi Interaktif**: Histogram, grafik antrean, dan perbandingan metrik
    - 📈 **Analisis Lengkap**: Statistik detail untuk setiap skenario
    - 💡 **Kesimpulan dan Rekomendasi**: Analisis ekonomi kualitatif
    
    #### Cara Menggunakan:
    1. Atur parameter simulasi di sidebar
    2. Klik tombol "🚀 Jalankan Simulasi"
    3. Jelajahi hasil melalui berbagai tab
    4. Download data jika diperlukan
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>Simulasi Sistem Drive-Thru | Pemodelan dan Simulasi | Dibuat dengan Streamlit & SimPy</p>
</div>
""", unsafe_allow_html=True)

